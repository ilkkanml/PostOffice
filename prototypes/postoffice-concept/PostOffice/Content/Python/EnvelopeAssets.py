# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the same envelope print follow the top sheet into the player's hand?
# Date: 2026-12-29
"""Import three envelope faces in the editor. No level changes."""
from pathlib import Path
import unreal as u

DEST = '/Game/Night/Envelopes'
FILES = ('01-hava-postasi.png', '02-resmi-yazi.png', '03-su-izi.png')
E, A = u.MaterialEditingLibrary, u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()


def sources():
    """Find the approved original PNGs outside the isolated checkout."""
    for root in Path(__file__).resolve().parents:
        folder = root / 'design' / 'concepts' / 'zarf'
        if all((folder / name).is_file() for name in FILES):
            return [folder / name for name in FILES]
    raise FileNotFoundError('Missing original envelope PNGs')


def import_face(path, i):
    """Import a texture, honoring the actual path chosen by Interchange."""
    key = DEST + '/T_Envelope%d' % i
    if A.does_asset_exist(key):
        face = u.load_asset(key)
        if not isinstance(face, u.Texture2D):
            raise TypeError(key)
        u.log('ENVELOPE reused ' + key)
        return face
    task = u.AssetImportTask()
    task.automated = True
    task.save = True
    task.replace_existing = True
    task.filename = str(path)
    task.destination_path = DEST
    task.destination_name = 'T_Envelope%d' % i
    TOOLS.import_asset_tasks([task])
    assets = list(task.imported_object_paths)
    for item in assets:
        tex = u.load_asset(str(item))
        if isinstance(tex, u.Texture2D):
            u.log('ENVELOPE imported %s => %s' % (path.name, item))
            return tex
    raise RuntimeError('Failed envelope import %s: %s' % (path, assets))


def material(name, texture, uv, brightness):
    """Build a separate, unlit hand or stack print with the correct orientation."""
    path = DEST + '/' + name
    if A.does_asset_exist(path):
        m = u.load_asset(path)
        if not isinstance(m, u.Material):
            raise TypeError(path)
        E.delete_all_material_expressions(m)
    else:
        m = TOOLS.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    if not m:
        raise RuntimeError(path)
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
    coord = E.create_material_expression(m, u.MaterialExpressionTextureCoordinate, -760, -80)
    image = E.create_material_expression(m, u.MaterialExpressionTextureObject, -760, 150)
    image.set_editor_property('texture', texture)
    out = E.create_material_expression(m, u.MaterialExpressionCustom, -350, 0)
    args = []
    for key in ('TexUV', 'Paper'):
        arg = u.CustomInput()
        arg.set_editor_property('input_name', key)
        args.append(arg)
    out.set_editor_property('inputs', args)
    out.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
    out.set_editor_property('code', 'float2 p = %s; return Texture2DSample(Paper, PaperSampler, p).rgb * %.3f;' % (uv, brightness))
    for src, key in ((coord, 'TexUV'), (image, 'Paper')):
        if not E.connect_material_expressions(src, '', out, key):
            raise RuntimeError(name + ' input ' + key)
    if not E.connect_material_property(out, '', u.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(name + ' emissive')
    errors = E.recompile_material(m)
    if errors:
        raise RuntimeError(str(errors))
    if not A.save_loaded_asset(m, False):
        raise RuntimeError('Failed saving ' + path)
    u.log('ENVELOPE saved ' + path)


for index, source in enumerate(sources()):
    face = import_face(source, index)
    material('M_Hand%d' % index, face, 'float2(TexUV.y, 1.0-TexUV.x)', 3.2)
    material('M_Stack%d' % index, face, 'TexUV', 1.48)
u.log('ENVELOPE complete 3 textures 6 materials')
