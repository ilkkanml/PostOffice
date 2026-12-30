# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a flashlight and emergency lighting keep the archive legible during a cut?
# Date: 2026-12-29
"""One camera torch, room-local practical lamps and low, independent clue lights."""
import math
import unreal as u
import ShiftLayout as L

# Local centimetres, luminous intensity in cd. Reserve a faint pool on the way back.
_GUIDES = {
    3: (((280, 66, 174), 32, 360), ((490, 797, 60), 5, 409)),
    5: (((96, 410, 111), 13, 348), ((296, 835, 57), 6, 377)),
    11: (((850, 690, 65), 11, 457), ((527, 1120, 53), 8, 500)),
    14: (((615, 100, 85), 14, 434), ((574, 745, 54), 7, 520),
         ((574, 1242, 51), 7, 415)),
}
_TORCH_CD = 145.


def _fixture(component, radius, color, shadow):
    """Set shared photometric units before taking the light offline."""
    component.set_editor_property('intensity_units', u.LightUnits.CANDELAS)
    component.set_attenuation_radius(radius)
    component.set_light_color(u.LinearColor(*color, 1.))
    component.set_cast_shadows(shadow)
    component.set_volumetric_scattering_intensity(.22 if shadow else .12)
    component.set_indirect_lighting_intensity(.22)
    component.set_intensity(0.)


def build(spawn, tag):
    """Bake once in NightBake, without scanning the room's meshes at runtime."""
    ids = {}
    for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
        if a.tags:
            continue  # Don't retag a belt, a player interaction or another module's prop.
        if isinstance(a, u.PointLight):
            group = 'nightlamp'
        elif isinstance(a, u.StaticMeshActor):
            mat = a.static_mesh_component.get_material(0)
            if not mat or mat.get_name() not in ('MI_tube', 'MI_bulb'):
                continue
            group = 'nightglass'
        else:
            continue
        p = a.get_actor_location()
        room = L.inside(p.x, p.y)
        if room and room['n'] in _GUIDES:
            prefix = '%s_%d_' % (group, room['n'])
            i = ids.get(prefix, 0)
            tag(a, prefix + str(i))
            ids[prefix] = i + 1
    u.log('NIGHT local circuits ' + str(ids))
    torch = tag(spawn(u.SpotLight, (0, 0, -640)), 'nighttorch')
    cone = torch.get_component_by_class(u.SpotLightComponent)
    _fixture(cone, 1400., (1., .868, .65), True)
    cone.set_source_radius(2.)
    cone.set_outer_cone_angle(24.)
    cone.set_inner_cone_angle(8.)
    for n, guides in _GUIDES.items():
        for i, (pos, _, radius) in enumerate(guides):
            a = spawn(u.PointLight, L.world(L.ROOMS[n-1], *pos))
            tag(a, 'nightguide_%d_%d' % (n, i))
            c = a.get_component_by_class(u.PointLightComponent)
            tint = (.38, .61, 1.) if (n, i) == (3, 0) else (1., .49, .18)
            _fixture(c, radius, tint, False)
            c.set_source_radius(18.)


class Lights:
    """Own only the overlay. Never touch another room, hall, or gameplay state."""

    def __init__(self, game):
        self.lamp = game.actors['nighttorch']
        self.beam = self.lamp.get_component_by_class(u.SpotLightComponent)
        self.enabled = False
        self.circuits = {n: [] for n in _GUIDES}
        self.unlit = u.load_asset('/Game/Night/Surfaces/MI_darkstone')
        for key, actor in game.actors.items():
            if not key.startswith(('nightlamp_', 'nightglass_', 'nightguide_')):
                continue
            group, n, index = key.split('_')
            n = int(n)
            p = actor.get_actor_location()
            _, y = L.local(L.ROOMS[n-1], p.x, p.y)
            # In room 11 the outage travels from doorway to back wall.
            delay = max(0., 1. - y / L.ROOMS[n-1]['d']) * .98 if n == 11 else 0.
            if group == 'nightglass':
                c = actor.static_mesh_component
                live, cut = c.get_material(0), self.unlit
            else:
                c = actor.get_component_by_class(u.PointLightComponent)
                live = c.intensity
                if group == 'nightguide':
                    cut = _GUIDES[n][int(index)][1]
                    delay = 0.
                else:
                    # Windows retain cool ambient light. Only the electrics go out.
                    cut = live * .14 if y < 130 else 0.
            self.circuits[n].append([c, live, cut, delay, False, group])

    def torch(self, enabled, eye, pitch, yaw):
        """Aim a gently offset beam towards a point four metres ahead."""
        if enabled:
            # The HUD uses real cards at 21 cm. Keep every card behind the lens,
            # including when the player looks straight up or down.
            a, p = math.radians(yaw), math.radians(pitch)
            along = 24*math.cos(p)+10*math.sin(p)
            origin = u.Vector(eye[0]+along*math.cos(a)-13*math.sin(a),
                              eye[1]+along*math.sin(a)+13*math.cos(a),
                              eye[2]+24*math.sin(p)-10*math.cos(p))
            aim = u.Rotator(pitch=pitch + 1.4, yaw=yaw - 1.85)
            self.lamp.set_actor_location_and_rotation(origin, aim, False, True)
        if enabled != self.enabled:
            self.beam.set_intensity(_TORCH_CD if enabled else 0.)
            self.enabled = enabled

    def pose(self, n, t, duration):
        """Switch each fixture only once per edge, including early room exits."""
        for item in self.circuits.get(n, ()):
            c, live, cut, delay, previous, group = item
            dark = delay <= t < duration
            if dark == previous:
                continue
            if group == 'nightglass':
                c.set_material(0, cut if dark else live)
            else:
                c.set_intensity(cut if dark else live)
            item[4] = dark
