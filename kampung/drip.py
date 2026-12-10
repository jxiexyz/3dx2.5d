"""Small, episode-clock drips from a fixed visible joint to an authored surface."""
import math

from PIL import ImageDraw

GRAVITY = 9.81


def seconds(height):
    return math.sqrt(2 * height / GRAVITY)


def state(source_y, surface_y, release, build, now, neck=.0):
    """Bottom of the pendant/drop is the contact point, not its center."""
    dt = now - release
    fall_from = source_y - neck
    t_hit = seconds(fall_from - surface_y)
    if dt < 0:
        if dt < -build:
            return None
        return "attached", source_y, 1 + .44 * ((dt + build) / build) ** 3, dt
    if dt < t_hit:
        return "falling", fall_from - .5 * GRAVITY * dt * dt, 1 + .28 * dt / t_hit, dt
    return "contact", surface_y, 1., dt - t_hit


def shape(image, camera, source, surface_y, spec, now):
    width = spec.get("radius", .006)
    row = state(source[1], surface_y, spec["release"], spec.get("build", .8), now, 2.45*1.44*width)
    if row is None:
        return
    phase, height, aspect, t = row
    x, _, z = source
    ink = ImageDraw.Draw(image, "RGBA")
    if phase == "contact":
        if t > 3.:
            return
        # The small dark patch lies on the projected tabletop/lid, not the image plane.
        r = width * (1.25 + 1.9 * min(1., t / .13))
        flat = [(x + r*math.cos(i*math.tau/14), surface_y+.0005,
                 z + .73*r*math.sin(i*math.tau/14)) for i in range(14)]
        poly = camera.polygon(flat)
        if len(poly) > 2:
            ink.polygon(poly, fill=(33,62,60,91))
            rim = poly[1:4]
            if len(rim) == 3:
                ink.line(rim, fill=(202,211,193,63), width=max(1, round(image.height/1550)))
        if t < .12:
            for j, angle in enumerate((.63, 2.75, 4.83)):
                u = (3.0+j*.45)*r*t/.12
                y = max(0., (.47 + .095*j)*t - .5*GRAVITY*t*t)
                p = camera.point((x+u*math.cos(angle),surface_y+y+.003,z+u*math.sin(angle)))
                if p:
                    rad = max(.6, image.height/1220) * (1-t/.16)
                    ink.ellipse((p[0]-rad,p[1]-rad,p[0]+rad,p[1]+rad),
                                fill=(216,231,216,round(132*(1-t/.12))))
        return
    attached = phase == "attached"
    pixel = camera.pixels((x,height,z))
    pos = camera.point((x,height,z))
    if pos is None or pixel is None:
        return
    u,v = pos
    r = width * pixel
    top = v if attached else v - 2.45 * r * aspect
    bot = v + 2.45*r*aspect if attached else v
    h = bot-top
    # Subdued cool transmitted body, dark edge, a single lit glint. The neck is
    # connected to timber in the pendant stage; it does not hang in empty air.
    outline = [(u-.21*r,top),(u+.21*r,top),(u+.55*r,top+.44*h),
               (u+.99*r,top+.72*h),(u+.74*r,top+.93*h),(u,bot),
               (u-.65*r,top+.94*h),(u-.95*r,top+.74*h),(u-.57*r,top+.45*h)]
    ink.polygon(outline, fill=(119,155,150,94))
    ink.line(outline[4:9],fill=(23,53,59,127),width=max(1,round(r*.15)),joint="curve")
    ink.line([(u-.53*r,top+.54*h),(u-.62*r,top+.67*h),(u-.44*r,top+.79*h)],
             fill=(226,232,211,166),width=max(1,round(r*.24)),joint="curve")
