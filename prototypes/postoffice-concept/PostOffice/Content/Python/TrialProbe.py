# PROTOTYPE - NOT FOR PRODUCTION
# Question: Which camera and text operations are exposed for this editor build?
# Date: 2026-12-28
import unreal as u
for c,names in {
    u.CameraActor: ['get_camera_component','camera_component'],
    u.CameraComponent:['set_field_of_view','set_constraint_aspect_ratio'],
    u.PlayerController:['set_view_target_with_blend','get_view_target'],
    u.TextRenderComponent:['set_text','set_world_size','set_text_render_color'],
    u.Actor:['set_actor_hidden_in_game','set_actor_location_and_rotation'],
    u.PrimitiveComponent:['set_cast_shadow'],
    u.SystemLibrary:['execute_console_command']
}.items():
    for name in names:
        u.log('TRIAL DOC '+name+' '+str(getattr(c,name,None).__doc__).split('\n')[0])
