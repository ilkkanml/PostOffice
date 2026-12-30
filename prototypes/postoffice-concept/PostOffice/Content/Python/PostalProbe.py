# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28
import unreal as u
for t in ['World','GameplayStatics','EditorLevelLibrary','UnrealEditorSubsystem','EditorActorSubsystem','LevelEditorSubsystem','StaticMeshActor','StaticMeshComponent','TextRenderComponent','MaterialEditingLibrary','MaterialExpressionConstant3Vector','MaterialInstanceDynamic','PlayerController','PlayerCameraManager','Key','Actor','InputLibrary','KismetRenderingLibrary','AutomationLibrary','SceneComponent','PointLightComponent','PostProcessSettings','PythonScriptLibrary','SystemLibrary','EditorLoadingAndSavingUtils','GameUserSettings','PlayerInput','BlueprintEditorLibrary']:
    c=getattr(u,t,None)
    u.log('POSTTYPE '+t+' '+','.join(a for a in dir(c) if not a.startswith('_')))
u.log("POST: worlds "+str(list(u.ObjectIterator(u.World))))
u.log("POST: ticks "+str([a for a in dir(u) if "tick_callback" in a]))
for k in [u.Key,u.TextRenderComponent.set_text,u.Actor.set_actor_location_and_rotation,u.GameplayStatics.get_player_controller]:
    u.log("POSTDOC "+str(k)+" "+str(k.__doc__).split('\n')[0])
