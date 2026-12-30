# PROTOTYPE - NOT FOR PRODUCTION
# Question: Which rendering and postprocess interfaces are installed?
# Date: 2026-12-29
import unreal as u
def info(x):
    u.log('NIGHT '+str(x))
for c in ['MaterialExpressionCustom','CustomInput','CustomMaterialOutputType','MaterialExpressionWorldPosition','MaterialExpressionVertexNormalWS','MaterialExpressionScalarParameter','MaterialExpressionVectorParameter','MaterialProperty','ExponentialHeightFogComponent','PostProcessSettings','MaterialEditingLibrary','EditorAssetLibrary','PointLightComponent','PostProcessVolume','MaterialExpressionComponentMask','InstancedStaticMeshComponent','Actor','SystemLibrary']:
    obj=getattr(u,c,None)
    ls=[m for m in dir(obj) if m.startswith(('CMOT','MP_','set_fog','set_volumetric','set_cast','set_source','set_indirect','set_visibility'))]
    if obj:
        info(c+' '+','.join(ls)[:480])
        for name in ['create_material_expression','connect_material_expressions','connect_material_property','recompile_material','set_material_instance_scalar_parameter_value','set_material_instance_vector_parameter_value','set_material_instance_parent','save_loaded_asset','set_fog_inscattering_color','set_fog_inscattering_luminance','set_fog_density','set_light_color','set_actor_location','set_actor_location_and_rotation','set_source_radius','set_cast_shadows','set_indirect_lighting_intensity','set_source_length','set_mobility','execute_console_command']:
            if hasattr(obj,name):
                info(name+' '+str(getattr(obj,name).__doc__).split('\n')[0])
    else:
        info('missing '+c)
for c,names in [(u.PostProcessSettings,'auto_exposure_min_brightness auto_exposure_max_brightness override_auto_exposure_min_brightness auto_exposure_bias vignette_intensity bloom_intensity film_grain_intensity motion_blur_amount color_saturation'),(u.CustomInput,'input_name')]:
    o=c()
    for name in names.split():
        try:
            info(name+'='+str(o.get_editor_property(name)))
        except Exception:
            info('missing '+name)
for c in [u.PostProcessVolume,u.ExponentialHeightFogComponent,u.MaterialExpressionCustom]:
    info(str([x for x in c.__doc__.split('\n') if any(k in x for k in ['unbound','fog_inscattering','output_type','inputs (','code (','fog_density','volumetric_fog ('])])[:550])
