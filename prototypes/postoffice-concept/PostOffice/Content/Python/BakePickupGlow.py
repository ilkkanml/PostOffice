# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a pickup stand out without colouring the paper or drawing a HUD box?
"""Bake the camera's outer glow in the Unreal editor with -PostBuild."""
import unreal as u

DIRECTORY='/Game/Night/Stationery'
NAME='M_PickupGlow'
E=u.MaterialEditingLibrary
A=u.EditorAssetLibrary
OUTPUT=u.MaterialProperty.MP_EMISSIVE_COLOR

# Only the current pickup writes custom depth in this map. Work in scene-depth
# texels, independent of the HUD scale. Leave covered pixels and the interior alone.
CODE="""
float3 base = Original.rgb;
if (PickZ.r > 0 && PickZ.r < 100000.0) return base;
const float2 rays[8] = {
    float2(1,0), float2(-1,0), float2(0,1), float2(0,-1),
    float2(.707,.707), float2(.707,-.707), float2(-.707,.707), float2(-.707,-.707)
};
// Reject empty neighbourhoods before sampling scene depth around an edge.
float nearby = 0;
[unroll] for (int j=0; j<8; ++j) {
    float testZ = SceneTextureFetch(PPI_CustomDepth, rays[j] * 5.0).r;
    nearby += (testZ > 0 && testZ < 100000.0) ? 1 : 0;
}
[branch] if (nearby == 0) return base;
float halo = 0;
const float radii[4] = {1.0, 2.2, 3.7, 5.0};
const float weights[4] = {.56, .43, .28, .14};
[unroll] for (int ring = 0; ring < 4; ++ring) {
    float radius = radii[ring];
    float weight = weights[ring];
    [unroll] for (int i=0; i<8; ++i) {
        float2 delta = rays[i] * radius;
        float z = SceneTextureFetch(PPI_CustomDepth, delta).r;
        if (z > 0 && z < 100000.0 && z <= WorldZ.r + .65 * radius + .6) {
            float scene = SceneTextureFetch(PPI_SceneDepth, delta).r;
            // Taper the existing occlusion limit on sloping close-up paper.
            float visibility = 1.0 - smoothstep(.12, .30, z - scene);
            halo += visibility * weight;
        }
    }
}
// Linear neutral white before the tone map. Match the exposure convention
// of PostProcessInput0 and never darken already bright edges.
float3 glow = float3(.72,.72,.72);
#if !POST_PROCESS_DISABLE_PRE_EXPOSURE_SCALE
glow *= View.OneOverPreExposure;
#endif
return lerp(base, max(base, glow), min(.54, halo * .14));
"""


def bake():
    path=DIRECTORY+'/'+NAME
    if A.does_asset_exist(path):
        mat=A.load_asset(path)
        node=E.get_material_property_input_node(mat,OUTPUT)
        if not isinstance(node,u.MaterialExpressionCustom):
            raise RuntimeError('Unexpected existing material graph')
    else:
        mat=u.AssetToolsHelpers.get_asset_tools().create_asset(NAME,DIRECTORY,u.Material,u.MaterialFactoryNew())
        mat.set_editor_property('material_domain',u.MaterialDomain.MD_POST_PROCESS)
        node=E.create_material_expression(mat,u.MaterialExpressionCustom,-400,0)
        node.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
        ids=u.SceneTextureId
        sources=(('Original',ids.PPI_POST_PROCESS_INPUT0),('PickZ',ids.PPI_CUSTOM_DEPTH),
                 ('WorldZ',ids.PPI_SCENE_DEPTH))
        pins=[]
        for name,_ in sources:
            pin=u.CustomInput()
            pin.set_editor_property('input_name',name)
            pins.append(pin)
        node.set_editor_property('inputs',pins)
        for i,(name,texture) in enumerate(sources):
            sample=E.create_material_expression(mat,u.MaterialExpressionSceneTexture,-780,(i-1)*235)
            sample.set_editor_property('scene_texture_id',texture)
            if not E.connect_material_expressions(sample,'',node,name):
                raise ValueError(name)
        if not E.connect_material_property(node,'',OUTPUT):
            raise ValueError('Glow output')
    # Resolve the halo with the same temporal sample as the paper silhouette.
    # Apply to already-baked materials too. Do not change the camera or AA CVars.
    mat.set_editor_property('blendable_location',u.BlendableLocation.BL_SCENE_COLOR_AFTER_DOF)
    node.set_editor_property('code',CODE)
    errors=E.recompile_material(mat)
    if errors:
        raise ValueError(errors)
    if not A.save_loaded_asset(mat,False):
        raise RuntimeError('Pickup glow save failed')
    u.log('GLOW saved '+path)


bake()

