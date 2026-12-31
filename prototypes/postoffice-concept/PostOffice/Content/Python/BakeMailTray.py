# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can fixed-width envelopes keep their edge detail in both tray views?
"""Editor only. Import ShapeTray.py output without touching levels or existing props."""
import json
from pathlib import Path
import unreal as u
import BakeCassette
import BakePressBody

SOURCE=Path(__file__).resolve().parents[2]/'SourceArt'

def material(palette):
    """Transmit a little light through paper and preserve shadow on the metal frame."""
    edit=u.MaterialEditingLibrary
    name='M_PostTray'
    directory='/Game/Night/MailTray'
    if u.EditorAssetLibrary.does_asset_exist(directory+'/'+name):
        return u.load_asset(directory+'/'+name)
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,directory,u.Material,u.MaterialFactoryNew())
    uv=edit.create_material_expression(mat,u.MaterialExpressionTextureCoordinate,-920,0)
    colour='int k=int(floor(ST.x)); float4 finish=float4(0.,0.,0.,.5);\n'
    metal='int k=int(floor(ST.x));\n'
    for i,(hexcode,r,m,*_) in enumerate(palette.values()):
        rgb=','.join('%.7f'%v for v in BakeCassette.linear(hexcode))
        colour+='if(k==%d) finish=float4(%s,%.4f);\n'%(i,rgb,r)
        metal+='if(k==%d) return %.4f;\n'%(i,m)
    def channel(prop,code,ty,y):
        node=edit.create_material_expression(mat,u.MaterialExpressionCustom,-570,y)
        st=u.CustomInput()
        st.set_editor_property('input_name','ST')
        node.set_editor_property('inputs',[st])
        node.set_editor_property('code',code)
        node.set_editor_property('output_type',getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(ty)))
        if not edit.connect_material_expressions(uv,'',node,'ST'):
            raise RuntimeError(name+' UV')
        if not edit.connect_material_property(node,'',getattr(u.MaterialProperty,'MP_'+prop)):
            raise RuntimeError(name+' '+prop)
    # The inked top uses its original print. Reduce the glancing highlights on
    # the separate pale side folds, including at the strongly lit desk lamp.
    paper='bool paper=(k==7 || (k>=14 && k<=16));\n'
    wear=BakeCassette.WEAR.split('return float4')[0]
    channel('BASE_COLOR',colour+wear+paper+'return c*(paper ? .28 : 1.);',3,-440)
    channel('ROUGHNESS',colour+'return finish.a;',1,-200)
    channel('METALLIC',metal+'return 0.;',1,40)
    channel('EMISSIVE_COLOR',colour+paper+"""
        if (paper) return finish.rgb * float3(1.28,1.12,.94);
        if (k==4 || k==5 || k==6) return finish.rgb*.64;
        return finish.rgb*.76;""",3,270)
    errors=edit.recompile_material(mat)
    if errors or not u.EditorAssetLibrary.save_loaded_asset(mat,False):
        raise RuntimeError(str(errors or 'Failed to save the tray finish'))
    return mat

def build():
    """Keep the postal palette shared with the cassette and paper quantities."""
    data=json.loads((SOURCE/'MailTray'/'TrayMesh.json').read_text('utf8'))
    assert data['units']=='cm' and len(data['models'])==12
    palette=json.loads((SOURCE/'Volumes'/'Spent.json').read_text('utf8'))['finish']
    finish=material(palette)
    for name,model in data['models'].items():
        path='/Game/Night/MailTray/SM_'+name
        mesh=BakePressBody.register(name,model,path=path,finish='teal')
        if mesh.get_material(0)!=finish:
            mesh.set_material(0,finish)
            if not u.EditorAssetLibrary.save_loaded_asset(mesh,False):
                raise RuntimeError(name)
        assert mesh.get_num_sections(0)==1
    u.log('MAIL TRAY READY 12 / '+finish.get_name())

if __name__=='__main__':
    build()
