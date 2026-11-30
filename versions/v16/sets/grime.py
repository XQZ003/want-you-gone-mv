"""S27 companion cube weathering, inserted under the existing scar layers."""
from .scar import _math, _mix, _smooth_step

# Top dust, fine debris, recessed dirt, edge wear, low soot, faded pigment, then soot rise in cube sizes.
_PROFILES = {
    'A': ((0.28, 0.32, 0.25, 0.18, 0.22, 0.15), -0.07),
    'B': ((0.52, 0.60, 0.58, 0.68, 0.66, 0.37), 0.0),
    'C': ((0.74, 0.80, 0.82, 0.90, 1.00, 0.60), 0.19),
}


def _set(tree, socket, value):
    if isinstance(value, (tuple, float, int)):
        socket.default_value = value
    else:
        tree.links.new(value, socket)


def _vector(tree, operation, a, b):
    node = tree.nodes.new('ShaderNodeVectorMath')
    node.operation = operation
    _set(tree, node.inputs[0], a)
    _set(tree, node.inputs['Scale'] if operation == 'SCALE' else node.inputs[1], b)
    return node.outputs['Vector']


def _noise(tree, coord, scale, detail, label):
    node = tree.nodes.new('ShaderNodeTexNoise')
    node.label = label
    node.inputs['Scale'].default_value = scale
    node.inputs['Detail'].default_value = detail
    tree.links.new(coord, node.inputs['Vector'])
    return node.outputs['Fac']


def _axes(tree, vector):
    node = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(vector, node.inputs[0])
    return tuple(node.outputs)


def _scar_inputs(bsdf):
    # scar.apply(..., burnt=True) ends in gouge, chip rim, then the original ash.
    # Inject before all three, so their masks and material values stay intact.
    for channel in ('Base Color', 'Roughness', 'Metallic'):
        socket = bsdf.inputs[channel]
        for _ in range(3):
            mix = socket.links[0].from_node
            socket = next(i for i in mix.inputs if i.name == 'A' and i.enabled)
        yield socket


def _weather(tree, root, size, bsdf, profile, soot_rise):
    def math(op, a, b=None):
        return _math(tree, op, a, b)

    def step(value, low, high, invert=False):
        return _smooth_step(tree, value, low, high, flip=invert)

    def mul(a, b):
        return math('MULTIPLY', a, b)

    def mix(a, b, mask, kind='RGBA'):
        return _mix(tree, a, b, mask, kind)

    def source(socket):
        if socket.is_linked:
            return socket.links[0].from_socket
        return tuple(socket.default_value) if socket.type == 'RGBA' else socket.default_value

    color_socket, rough_socket, metal_socket = _scar_inputs(bsdf)
    original_color, rough, metal = map(source, (color_socket, rough_socket, metal_socket))
    dust_gain, chaff_gain, dirt_gain, wear_gain, soot_gain, pigment_gain = profile
    tex = tree.nodes.new('ShaderNodeTexCoord')
    tex.label = 'Grime / cube-local coordinates'
    tex.object = root
    coord = _vector(tree, 'SCALE', tex.outputs['Object'], 1.0 / size)
    x, y, z = _axes(tree, coord)
    ax, ay, az = (math('ABSOLUTE', axis) for axis in (x, y, z))
    largest = math('MAXIMUM', math('MAXIMUM', ax, ay), az)
    second = math('MAXIMUM', math('MINIMUM', ax, ay),
                  math('MINIMUM', math('MAXIMUM', ax, ay), az))
    broad = _noise(tree, coord, 5.5, 3.0, 'Uneven deposit')
    grit = _noise(tree, coord, 36.0, 3.0, 'Grains and broken paint')
    fine = _noise(tree, coord, 145.0, 2.0, 'Fine sediment')

    # Recessed panels and the sheltered side of the corner brackets.
    depth = step(largest, 0.423, 0.482, True)
    panel_edge = mul(step(second, 0.22, 0.36), depth)
    ring = mul(step(second, 0.155, 0.206), step(second, 0.235, 0.285, True))
    recessed = math('MAXIMUM', panel_edge, mul(mul(ring, depth), 0.55))
    dirt = mul(mul(recessed, step(grit, 0.31, 0.67)), dirt_gain)

    # A broken tide line that rises farther where soot has soaked into the dirt.
    breakup = mul(math('SUBTRACT', broad, 0.48), 0.49)
    low_band = step(math('ADD', z, breakup), -0.43 + soot_rise, 0.18 + soot_rise, True)
    soot = mul(mul(low_band, step(broad, 0.30, 0.70)), soot_gain)
    mud = mul(mul(step(math('ADD', z, breakup), -0.49, -0.24, True),
                  step(grit, 0.46, 0.69)), soot_gain * 0.65)

    # Powder on the upward face, with a few elongated flakes in the heavier dust.
    upward = mul(step(z, 0.35, 0.465), step(math('MAXIMUM', ax, ay), 0.43, 0.50, True))
    dust = mul(mul(upward, step(broad, 0.32, 0.69)), dust_gain)
    flake_vector = _vector(tree, 'MULTIPLY', coord, (6.0, 21.0, 1.0))
    flakes = tree.nodes.new('ShaderNodeTexVoronoi')
    flakes.label = 'Sparse straw fragments on top'
    flakes.voronoi_dimensions = '2D'
    flakes.inputs['Scale'].default_value = 1.65
    tree.links.new(flake_vector, flakes.inputs['Vector'])
    fragment_color = tree.nodes.new('ShaderNodeSeparateColor')
    tree.links.new(flakes.outputs['Color'], fragment_color.inputs[0])
    flake_selection = step(fragment_color.outputs[0], 0.73, 0.87)
    flake_shape = step(flakes.outputs['Distance'], 0.06, 0.17, True)
    chaff = mul(mul(mul(upward, flake_shape), flake_selection), chaff_gain)

    # Metal shows in interrupted patches where two exterior planes meet.
    exposed = mul(step(largest, 0.449, 0.492), step(second, 0.348, 0.438))
    wear = mul(mul(exposed, step(grit, 0.49, 0.72)), wear_gain)
    rgb = tree.nodes.new('ShaderNodeSeparateColor')
    _set(tree, rgb.inputs[0], original_color)
    red, green, blue = rgb.outputs[:3]
    pink = mul(step(math('SUBTRACT', red, green), 0.045, 0.24),
               step(math('SUBTRACT', blue, green), 0.012, 0.10))
    fade = mul(mul(pink, step(broad, 0.25, 0.73)), pigment_gain)
    peel = mul(mul(pink, step(grit, 0.59, 0.75)), pigment_gain)

    color = mix(original_color, (0.40, 0.28, 0.27, 1.0), fade)
    color = mix(color, (0.39, 0.36, 0.32, 1.0), peel)
    for mask, tint, finish, metallic in (
        (soot, (0.051, 0.039, 0.030, 1.0), 0.91, 0.02),
        (mud, (0.15, 0.092, 0.057, 1.0), 0.93, 0.0),
        (dirt, (0.085, 0.058, 0.040, 1.0), 0.87, 0.0),
        (dust, (0.47, 0.365, 0.245, 1.0), 0.83, 0.0),
        (chaff, (0.66, 0.40, 0.15, 1.0), 0.77, 0.0),
        (wear, (0.28, 0.25, 0.217, 1.0), 0.23, 0.91),
    ):
        color = mix(color, tint, mask)
        rough = mix(rough, finish, mask, 'FLOAT')
        metal = mix(metal, metallic, mask, 'FLOAT')
    for socket, output in zip((color_socket, rough_socket, metal_socket), (color, rough, metal)):
        tree.links.new(output, socket)

    # Keep the imported normal map and add shallow relief where deposits collect.
    normal = bsdf.inputs['Normal']
    bump = tree.nodes.new('ShaderNodeBump')
    bump.label = 'Dry residue / shallow relief'
    bump.inputs['Distance'].default_value = size * 0.0015
    bump.inputs['Strength'].default_value = 0.36
    if normal.is_linked:
        tree.links.new(normal.links[0].from_socket, bump.inputs['Normal'])
    residue = math('MAXIMUM', math('MAXIMUM', dust, dirt), math('MAXIMUM', mud, soot))
    height = math('ADD', mul(fine, residue), mul(chaff, 0.45))
    tree.links.new(height, bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], normal)




# Burn height, side contact, soot, ground mud, deposits, abrasion, pigment fade.
_BURN_PROFILES = {
    'C2': (-0.145, 0.13, 0.84, 0.73, 0.54, 0.68, 0.52),
    'D': (0.016, 0.27, 0.97, 0.87, 0.72, 0.82, 0.69),
    'E': (0.172, 0.42, 1.00, 0.93, 0.86, 0.96, 0.81),
}


def _burn_weather(tree, root, size, bsdf, profile, strength):
    from functools import partial

    math = partial(_math, tree)
    step = partial(_smooth_step, tree)
    mix = partial(_mix, tree)

    def multiply(a, b):
        return math('MULTIPLY', a, b)

    def maximum(a, b):
        return math('MAXIMUM', a, b)

    def opacity(mask, gain):
        return multiply(mask, min(1.0, max(0.0, gain * strength)))

    def source(socket):
        if socket.is_linked:
            return socket.links[0].from_socket
        return tuple(socket.default_value) if socket.type == 'RGBA' else socket.default_value

    line, contact, soot_gain, mud_gain, dirt_gain, wear_gain, pigment_gain = profile
    color_socket, rough_socket, metal_socket = _scar_inputs(bsdf)
    color, rough, metal = map(source, (color_socket, rough_socket, metal_socket))

    tex = tree.nodes.new('ShaderNodeTexCoord')
    tex.label = 'Burn / cube-local coordinates'
    tex.object = root
    coord = _vector(tree, 'SCALE', tex.outputs['Object'], 1.0 / size)
    x, y, z = _axes(tree, coord)
    ax, ay, az = (math('ABSOLUTE', axis) for axis in (x, y, z))
    horizontal = maximum(ax, ay)
    largest = maximum(horizontal, az)
    second = maximum(math('MINIMUM', ax, ay), math('MINIMUM', horizontal, az))
    broad = _noise(tree, coord, 4.7, 2.0, 'Broad deposits')
    grains = _noise(tree, coord, 96.0, 2.0, 'Sand grains / relief only')

    # A broad char front climbs the contact flank. Long tongues cross one side of the emblem.
    flame_coord = _vector(tree, 'MULTIPLY', coord, (2.2, 2.2, 0.64))
    flame = _noise(tree, flame_coord, 4.0, 2.0, 'Vertical flame tongues')
    flank = step(x, -0.46, 0.17, True)
    lift = multiply(multiply(flank, step(z, 0.29, 0.49, True)), contact)
    waviness = math('ADD', multiply(math('SUBTRACT', flame, 0.46), 0.40),
                    multiply(math('SUBTRACT', broad, 0.50), 0.11))
    fire_height = math('SUBTRACT', math('SUBTRACT', z, lift), waviness)
    char = opacity(step(fire_height, line - 0.155, line + 0.044, True), soot_gain)
    toast = opacity(step(fire_height, line - 0.066, line + 0.172, True), 0.84 * soot_gain)

    # Thick soil pools along the landing edge and in protected panel pockets.
    soil_height = math('ADD', z, multiply(math('SUBTRACT', broad, 0.49), 0.33))
    low = step(soil_height, -0.46, -0.225, True)
    bottom_edge = multiply(step(horizontal, 0.28, 0.46), step(z, -0.47, -0.27, True))
    soil = opacity(multiply(maximum(low, bottom_edge), step(broad, 0.20, 0.57)), mud_gain)
    recess = step(largest, 0.400, 0.474, True)
    panel_pocket = step(second, 0.23, 0.35)
    badge_rim = multiply(step(second, 0.135, 0.20), step(second, 0.229, 0.282, True))
    pocket = multiply(recess, maximum(panel_pocket, multiply(badge_rim, 0.86)))
    dirt = opacity(multiply(pocket, step(broad, 0.27, 0.60)), dirt_gain)

    upper = step(z, 0.37, 0.48)
    dust = opacity(multiply(upper, step(broad, 0.19, 0.68)), 0.59 * dirt_gain)

    # Runoff starts at selected guard and bracket joins; every trace narrows downward.
    # Each anchor is (horizontal location, top height, lower end, width) in cube units.
    def runoff(axis, face, anchors):
        traces = 0.0
        for center, top, end, width in anchors:
            age = step(z, end, top - 0.025)
            offset = math('ADD', center, multiply(math('SUBTRACT', broad, 0.50), 0.025))
            distance = math('ABSOLUTE', math('SUBTRACT', axis, offset))
            taper = math('ADD', 0.53, multiply(age, 0.47))
            spread = math('DIVIDE', distance, taper)
            streak = multiply(step(spread, width * 0.32, width, True),
                              multiply(age, step(z, top - 0.019, top + 0.031, True)))
            traces = maximum(traces, streak)
        return multiply(face, traces)

    front = step(y, 0.29, 0.42)
    side = step(ax, 0.33, 0.448)
    front_drips = runoff(x, front, ((-0.318, 0.35, -0.09, 0.027),
                                     (-0.244, 0.24, -0.30, 0.014),
                                     (0.268, 0.31, -0.12, 0.023),
                                     (0.342, 0.11, -0.29, 0.013)))
    side_drips = runoff(y, side, ((0.277, 0.31, -0.20, 0.022),
                                  (-0.288, 0.25, -0.16, 0.017)))
    drips = opacity(maximum(front_drips, side_drips), 0.79 * dirt_gain)
    drips = multiply(drips, math('SUBTRACT', 1.0, multiply(char, 0.76)))

    # Broad, disconnected strips of bare metal on the leading edge.
    edge = multiply(step(largest, 0.453, 0.492), step(second, 0.371, 0.451))
    strip = _noise(tree, coord, 12.0, 1.0, 'Broken edge paint')
    chips = opacity(multiply(edge, step(strip, 0.39, 0.57)), wear_gain)

    # A few readable impact craters and short scratches on the exposed guards.
    def damage(center_x, center_z, rx, rz, tilt):
        dx = math('SUBTRACT', x, center_x)
        dz = math('SUBTRACT', math('SUBTRACT', z, center_z), multiply(dx, tilt))
        sx, sz = multiply(dx, 1.0 / rx), multiply(dz, 1.0 / rz)
        return step(math('ADD', multiply(sx, sx), multiply(sz, sz)), 0.025, 1.0, True)

    pits = maximum(damage(-0.358, 0.231, 0.038, 0.031, -0.21),
                   maximum(damage(-0.409, 0.173, 0.024, 0.018, 0.20),
                           damage(0.349, 0.167, 0.025, 0.026, 0.20)))
    cuts = maximum(damage(-0.367, 0.302, 0.073, 0.007, 0.23),
                   maximum(damage(-0.304, 0.186, 0.048, 0.007, -0.32),
                           damage(0.383, 0.306, 0.049, 0.009, -0.30)))
    impact = opacity(multiply(front, maximum(pits, cuts)), wear_gain)

    rgb = tree.nodes.new('ShaderNodeSeparateColor')
    _set(tree, rgb.inputs[0], color)
    red, green, blue = rgb.outputs[:3]
    pink = multiply(step(math('SUBTRACT', red, green), 0.034, 0.18),
                    step(math('SUBTRACT', blue, green), 0.006, 0.062))
    fade = opacity(multiply(pink, step(broad, 0.21, 0.62)), pigment_gain)
    color = mix(color, (0.41, 0.324, 0.227, 1.0), fade)
    for mask, tint, finish, metallic in (
        (toast, (0.119, 0.054, 0.026, 1.0), 0.81, 0.0),
        (char, (0.009, 0.0055, 0.0038, 1.0), 0.94, 0.0),
        (soil, (0.10, 0.052, 0.025, 1.0), 0.95, 0.0),
        (dirt, (0.079, 0.048, 0.025, 1.0), 0.91, 0.0),
        (drips, (0.26, 0.129, 0.049, 1.0), 0.77, 0.0),
        (dust, (0.44, 0.319, 0.181, 1.0), 0.92, 0.0),
        (chips, (0.080, 0.061, 0.048, 1.0), 0.33, 0.84),
        (impact, (0.164, 0.122, 0.090, 1.0), 0.49, 0.64),
    ):
        color = mix(color, tint, mask)
        rough = mix(rough, finish, mask, 'FLOAT')
        metal = mix(metal, metallic, mask, 'FLOAT')
    for socket, output in zip((color_socket, rough_socket, metal_socket), (color, rough, metal)):
        tree.links.new(output, socket)

    normal = bsdf.inputs['Normal']
    bump = tree.nodes.new('ShaderNodeBump')
    bump.label = 'Soil relief, dents and short scratches'
    bump.inputs['Distance'].default_value = size * 0.010
    bump.inputs['Strength'].default_value = 0.55
    if normal.is_linked:
        tree.links.new(normal.links[0].from_socket, bump.inputs['Normal'])
    grains_in_soil = multiply(multiply(grains, maximum(soil, dirt)), 0.30)
    height = math('SUBTRACT', grains_in_soil, math('ADD', multiply(impact, 0.72), multiply(chips, 0.26)))
    tree.links.new(height, bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], normal)

def apply(root, size, variant='B', strength=1.0):
    """Weather the mesh slots already isolated by scar.apply(root, size, burnt=True)."""
    if variant == 'none' or strength == 0:
        return root
    if variant in _PROFILES:
        gains, soot_rise = _PROFILES[variant]
        profile = tuple(min(1.0, max(0.0, gain * strength)) for gain in gains)
    else:
        profile = _BURN_PROFILES[variant]
    materials = {slot.material for obj in root.children_recursive if obj.type == 'MESH'
                 for slot in obj.material_slots if slot.material and slot.material.use_nodes}
    for material in materials:
        tree = material.node_tree
        bsdf = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
        if variant in _PROFILES:
            _weather(tree, root, size, bsdf, profile, soot_rise)
        else:
            _burn_weather(tree, root, size, bsdf, profile, strength)
    return root
