"""Optional browser renderer. The episode clock and metric rig stay in Python."""
import base64
from contextlib import ExitStack
from io import BytesIO
import os
from pathlib import Path

from PIL import Image

from . import ghost, ghost_art, ghost_stage, set_life, three_geometry
from .poses import MOTIONS
from .three_illustration import draw_hybrid, png

ASSETS = Path(__file__).with_name("three")
SUPPORTED_WORLD = {"id", "extent", "wind", "objects", "fields", "paths", "ground", "handheld",
                   "yard", "earth_material", "setting", "dressing", "atmosphere", "weather", "landform", "ground_cover", "window_lights", "signage", "set_activity", "environment"}
SUPPORTED_OBJECT = {"tree", "bamboo", "house", "neighbor_house", "marker", "bell", "authored", *three_geometry.STATIC}


def check_slice(shot, world, cast, contact):
    unsupported = set(world.data) - SUPPORTED_WORLD
    unsupported.update(o["kind"] for o in world.objects.values() if o["kind"] not in SUPPORTED_OBJECT)
    if world.data.get("setting",{}).get("shelf"):
        unsupported.add("setting.shelf")
    if world.landform and (world.data.get("fields") or world.data.get("ground")):
        unsupported.add("landform combined with legacy flat fields/ground")
    if any(o.get("runoff") or o.get("drip") for o in world.objects.values()):
        unsupported.add("drip or runoff")
    for actor in shot["actors"]:
        design = cast[actor["id"]]
        if ghost.is_ghost(design):
            actions={"idle","look","haunt"}
        else:
            actions={"idle","walk","run","look","call","point","hold","turn",*MOTIONS}
        unsupported.update(event["act"] for event in actor.get("acting", []) if event["act"] not in actions)
    if unsupported:
        raise ValueError(f"Three.js cannot yet render {shot['id']} in {world.data['id']}: "
                         + ", ".join(sorted(unsupported)))


def apparition(world, design, staging, camera, palette, t, elapsed, strict):
    show,fragment,alpha=ghost_stage.presentation(staging,t,strict)
    if not show:return None
    pts=ghost.anchors(world,design,staging,t,elapsed)
    base,crown=pts["base"],pts["crown"]
    if camera.depth(base)<=camera.near:return None
    height=crown[1]-base[1]
    # Take the exact illustrated fragment/full plate with an unclipped metric
    # pivot. Its material only writes where opaque 3-D geometry allows it.
    if design['ghost']['form']=='detached_head':
        panel=(384,480); rendered_height=408; foot_y=442
    else:
        panel=(256,320); rendered_height=272; foot_y=295
    class OrthographicPlate:
        eye=camera.eye
        depth=camera.depth
        def point(self,q):
            return panel[0]*.5,foot_y-(q[1]-base[1])*rendered_height/height
    stamp=Image.new("RGBA",panel)
    art_tile=ghost_art.draw(stamp,OrthographicPlate(),palette,world,design,staging,
                           t,elapsed,(fragment,alpha) if fragment or alpha<1. else None,sprite=True)
    if art_tile is None:return None
    tile,at=art_tile
    stamp.paste(tile,at)
    half=(foot_y-panel[1]*.5)/rendered_height
    return dict(id=staging["id"],anchor=(base[0],base[1]+height*half,base[2]),
                size=(height*panel[0]/rendered_height,height*panel[1]/rendered_height),
                art=png(stamp),opaqueDepth=not fragment and alpha>=.97)


class ThreeFrames:
    def __init__(self):
        self.resources = ExitStack()
        self.page = None
        self.world_key = None
        self.lamps = ()
        self.shader_error = None

    def close(self):
        self.resources.close()
        self.page = None
        self.world_key = None
        self.lamps = ()
        self.shader_error = None

    def start(self):
        try:
            from playwright.sync_api import sync_playwright, Error
        except ImportError as exc:
            raise RuntimeError("Install the optional dependencies in docs/threejs.md") from exc
        modules = ASSETS / "node_modules/three/build"
        files = {"/" + name: modules / name for name in ("three.module.min.js", "three.core.min.js")}
        files.update({"/" + name: ASSETS / name for name in ("scene.js", "world.js", "actor.js", "surfaces.js", "water.js", "debris.js", "torch.js", "crowd.js", "environment.js", "focus.js")})
        files["/Reflector.js"]=ASSETS/"node_modules/three/examples/jsm/objects/Reflector.js"
        if not all(path.is_file() for path in files.values()):
            raise RuntimeError("Three.js modules missing: run npm ci --prefix kampung/three")
        self.browser_error = Error
        try:
            driver = self.resources.enter_context(sync_playwright())
            browser = driver.chromium.launch(
                executable_path=os.getenv("KITKAMPUNG_CHROMIUM"),
                args=["--enable-unsafe-swiftshader"])
            self.resources.callback(browser.close)
            self.page = browser.new_page(device_scale_factor=1)
            def console(message):
                if message.type in ("error","warning") and any(k in message.text for k in
                        ("THREE.WebGLProgram:","INVALID_VALUE","INVALID_OPERATION","INVALID_FRAMEBUFFER_OPERATION","texSubImage2D:")):
                    self.shader_error = message.text
            self.page.on("console", console)
            def serve(route):
                url = route.request.url
                origin = "http://kitkampung.local"
                path = url.removeprefix(origin)
                if url == origin + "/":
                    route.fulfill(content_type="text/html", body='<canvas></canvas><script type="importmap">{"imports":{"three":"/three.module.min.js"}}</script><script type="module" src="/scene.js"></script>')
                elif path in files:
                    route.fulfill(content_type="text/javascript", path=str(files[path]))
                else:
                    route.abort()
            self.page.route("**/*", serve)
            self.page.goto("http://kitkampung.local/")
            self.page.wait_for_function("typeof window.renderPicture === 'function'", timeout=15000)
        except Error as exc:
            self.close()
            raise RuntimeError(f"Three.js startup failed (see docs/threejs.md): {exc}") from exc

    def frame(self, shot, world, camera, palette, cast, t, elapsed, speech, contacts, wind, leaves, moved, torch=(), *, strict_ghost=False,walk_light=None,crowd_groups=(),palette_name=None,carry=None,focus_depth=None):
        if self.page is None:
            self.start()
        walking='walk' in shot.get('pov',{})
        key = (shot["world"], id(palette), walking)
        try:
            if key != self.world_key:
                canopies = {key: (stems, clusters, list(leaves.values()))
                            for key, (stems, clusters, leaves) in world.canopies.items()}
                if crowd_groups:
                    from .crowd import atlas
                    sheet=atlas(palette_name,{g.pack for g in crowd_groups},any(g.g.get('signs') for g in crowd_groups))
                else:sheet=None
                from .environment_materials import presentation_data
                metric=three_geometry.geometry(world,palette,set(moved))
                scene = dict(crowd=sheet,data=presentation_data(world,palette), fields=world.fields,
                             canopies=canopies,dust=world.path_textures,palette=palette,cast=cast,
                             walking=walking,terrainColor=metric['terrainTone'],metric=metric)
                self.page.evaluate("world => window.loadWorld(world)", scene)
                self.lamps=scene["metric"]["lamps"][:6] if palette.get("night") else ()
                self.world_key = key
            if carry and carry.rows:
                from .carry import actor_gear
                gear,rigs=actor_gear(world,cast,shot,camera,t,contacts,carry)
            else:gear,rigs=(),{}
            actors,apparitions = [],[]
            for actor in shot["actors"]:
                actor_id = actor["id"]
                if actor_id == shot.get("pov", {}).get("observer"):
                    continue
                design = {"hair":"crop", "garment":"trousers", **cast[actor_id]}
                if actor_id in rigs:design["_carry_mounts"]=rigs[actor_id]
                if carry:
                    design['_hand_mounts']={a['mount'] for a in carry.rows.get(actor_id,())}
                if ghost.is_ghost(design):
                    rendered=apparition(world,design,actor,camera,palette,t,elapsed,strict_ghost)
                    if rendered:apparitions.append(rendered)
                    continue
                mouth=speech.sample(shot["id"],actor_id,t) if speech else None
                rendered=draw_hybrid(world,design,actor,camera,palette,t,mouth,contacts.get(actor_id),self.lamps,elapsed=elapsed,wind=wind)
                if rendered:actors.append(rendered)
            for actor, wrists in set_life.frame(world,elapsed,moved):
                design = cast[actor['id']]
                rendered = draw_hybrid(world,design,actor,camera,palette,elapsed,None,wrists,self.lamps,
                                       elapsed=elapsed,wind=wind)
                if rendered:actors.append(rendered)
            params = dict(w=camera.width, h=camera.height, eye=camera.eye, basis=camera.basis[:2],
                          lens=camera.lens, near=camera.near, center=camera.center_x,
                          horizon=camera.horizon/camera.height, actors=actors, apparitions=apparitions, wind=wind, time=elapsed,
                          focusDepth=focus_depth,
                          metric=three_geometry.movement(world,palette,elapsed,leaves,moved,gear),
                          weather=three_geometry.weather(world,camera,elapsed),
                          flashlight=three_geometry.receivers(world,torch),walkLight=walk_light,
                          crowd=[r for g in crowd_groups for r in g.sample(camera,elapsed)],
                          bells={o["id"]: world.bell_tip(o, elapsed) for o in world.objects.values() if o["kind"]=="bell"})
            result = self.page.evaluate("frame => window.renderPicture(frame)", params)
            if self.shader_error:
                raise RuntimeError(f"Three.js WebGL failed in {shot['id']}: {self.shader_error}")
        except self.browser_error as exc:
            raise RuntimeError(f"Three.js failed in {shot['id']} at {t:.3f}s: {exc}") from exc
        with Image.open(BytesIO(base64.b64decode(result))) as frame:
            return frame.convert("RGB")
