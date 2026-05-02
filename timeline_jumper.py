bl_info = {
    "name": "Timeline Jumper",
    "author": "Nexorn",
    "version": (1, 1, 0),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > Timeline Jumper",
    "description": "Jump timeline frames with customizable shortcuts",
    "category": "Animation",
}

import bpy
from bpy.props import IntProperty, StringProperty, CollectionProperty, BoolProperty, EnumProperty
from bpy.types import PropertyGroup, Operator, Panel

# ---------------------------------------------------------------------------
# Keymap management
# ---------------------------------------------------------------------------

addon_keymaps = []  # list of (keymap, keymap_item) tuples

# All space types where the shortcut should be active
KEYMAP_SPACES = [
    ('Window',         'EMPTY'),        # global / fallback
    ('3D View',        'VIEW_3D'),
    ('Graph Editor',   'GRAPH_EDITOR'),
    ('Dopesheet',      'DOPESHEET_EDITOR'),
    ('NLA Editor',     'NLA_EDITOR'),
    ('Sequencer',      'SEQUENCE_EDITOR'),
    ('Clip Editor',    'CLIP_EDITOR'),
    ('Image',          'IMAGE_EDITOR'),
]


def get_key_items(self, context):
    return [
        ('NONE', 'None', ''),
        ('A','A',''), ('B','B',''), ('C','C',''), ('D','D',''), ('E','E',''),
        ('F','F',''), ('G','G',''), ('H','H',''), ('I','I',''), ('J','J',''),
        ('K','K',''), ('L','L',''), ('M','M',''), ('N','N',''), ('O','O',''),
        ('P','P',''), ('Q','Q',''), ('R','R',''), ('S','S',''), ('T','T',''),
        ('U','U',''), ('V','V',''), ('W','W',''), ('X','X',''), ('Y','Y',''),
        ('Z','Z',''),
        ('ZERO','0',''), ('ONE','1',''), ('TWO','2',''), ('THREE','3',''),
        ('FOUR','4',''), ('FIVE','5',''), ('SIX','6',''), ('SEVEN','7',''),
        ('EIGHT','8',''), ('NINE','9',''),
        ('F1','F1',''), ('F2','F2',''), ('F3','F3',''), ('F4','F4',''),
        ('F5','F5',''), ('F6','F6',''), ('F7','F7',''), ('F8','F8',''),
        ('F9','F9',''), ('F10','F10',''), ('F11','F11',''), ('F12','F12',''),
        ('NUMPAD_0','Numpad 0',''), ('NUMPAD_1','Numpad 1',''),
        ('NUMPAD_2','Numpad 2',''), ('NUMPAD_3','Numpad 3',''),
        ('NUMPAD_4','Numpad 4',''), ('NUMPAD_5','Numpad 5',''),
        ('NUMPAD_6','Numpad 6',''), ('NUMPAD_7','Numpad 7',''),
        ('NUMPAD_8','Numpad 8',''), ('NUMPAD_9','Numpad 9',''),
        ('NUMPAD_PLUS','Numpad +',''), ('NUMPAD_MINUS','Numpad -',''),
        ('LEFT_ARROW','Left Arrow',''), ('RIGHT_ARROW','Right Arrow',''),
        ('UP_ARROW','Up Arrow',''), ('DOWN_ARROW','Down Arrow',''),
        ('PAGE_UP','Page Up',''), ('PAGE_DOWN','Page Down',''),
        ('HOME','Home',''), ('END','End',''),
        ('TAB','Tab',''), ('SPACE','Space',''),
    ]


def unregister_all_keymaps():
    for km, kmi in addon_keymaps:
        km.keymap_items.remove(kmi)
    addon_keymaps.clear()


def refresh_keymaps():
    unregister_all_keymaps()
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon
    if not kc:
        return
    shortcuts = bpy.context.scene.tj_shortcuts
    for i, item in enumerate(shortcuts):
        if item.key == 'NONE':
            continue
        # Register in every relevant space so it works everywhere
        for km_name, space_type in KEYMAP_SPACES:
            km = kc.keymaps.new(name=km_name, space_type=space_type)
            kmi = km.keymap_items.new(
                'tj.jump_frames_by_index',
                type=item.key,
                value='PRESS',
                ctrl=item.use_ctrl,
                shift=item.use_shift,
                alt=item.use_alt,
            )
            kmi.properties.index = i
            addon_keymaps.append((km, kmi))


# ---------------------------------------------------------------------------
# Data Model
# ---------------------------------------------------------------------------

class TJ_ShortcutItem(PropertyGroup):
    label: StringProperty(
        name="Label",
        description="Display name for this shortcut",
        default="Shortcut"
    )
    frames: IntProperty(
        name="Frames",
        description="Number of frames to jump (negative = backward)",
        default=10,
        min=-10000,
        max=10000,
    )
    key: EnumProperty(
        name="Key",
        description="Keyboard shortcut key",
        items=get_key_items,
        default=0,
    )
    use_ctrl: BoolProperty(name="Ctrl", default=False)
    use_shift: BoolProperty(name="Shift", default=False)
    use_alt: BoolProperty(name="Alt", default=False)


# ---------------------------------------------------------------------------
# Operators
# ---------------------------------------------------------------------------

class TJ_OT_JumpFrames(Operator):
    """Jump the specified number of frames forward or backward"""
    bl_idname = "tj.jump_frames"
    bl_label = "Jump Frames"
    bl_options = {'REGISTER', 'UNDO'}

    frames: IntProperty(default=0)

    def execute(self, context):
        scene = context.scene
        scene.frame_current = max(
            scene.frame_start,
            min(scene.frame_end, scene.frame_current + self.frames)
        )
        return {'FINISHED'}


class TJ_OT_JumpFramesByIndex(Operator):
    """Jump frames by shortcut index (called by keymap)"""
    bl_idname = "tj.jump_frames_by_index"
    bl_label = "Jump Frames by Index"
    bl_options = {'REGISTER', 'UNDO'}

    index: IntProperty(default=0)

    def execute(self, context):
        shortcuts = context.scene.tj_shortcuts
        if 0 <= self.index < len(shortcuts):
            item = shortcuts[self.index]
            scene = context.scene
            scene.frame_current = max(
                scene.frame_start,
                min(scene.frame_end, scene.frame_current + item.frames)
            )
        return {'FINISHED'}


class TJ_OT_AddShortcut(Operator):
    """Add a new shortcut"""
    bl_idname = "tj.add_shortcut"
    bl_label = "Add Shortcut"

    def execute(self, context):
        shortcuts = context.scene.tj_shortcuts
        item = shortcuts.add()
        item.label = f"Shortcut {len(shortcuts)}"
        item.frames = 10
        return {'FINISHED'}


class TJ_OT_RemoveShortcut(Operator):
    """Remove this shortcut"""
    bl_idname = "tj.remove_shortcut"
    bl_label = "Remove Shortcut"

    index: IntProperty()

    def execute(self, context):
        shortcuts = context.scene.tj_shortcuts
        if 0 <= self.index < len(shortcuts):
            shortcuts.remove(self.index)
            refresh_keymaps()
        return {'FINISHED'}


class TJ_OT_ApplyKeymaps(Operator):
    """Apply keyboard shortcut changes"""
    bl_idname = "tj.apply_keymaps"
    bl_label = "Apply Shortcuts"

    def execute(self, context):
        refresh_keymaps()
        self.report({'INFO'}, "Keyboard shortcuts updated!")
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# Panel
# ---------------------------------------------------------------------------

class TJ_PT_MainPanel(Panel):
    bl_label = "Timeline Jumper"
    bl_idname = "TJ_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Timeline Jumper"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        shortcuts = scene.tj_shortcuts

        # Current frame display
        box = layout.box()
        row = box.row()
        row.label(text="Current Frame:", icon='TIME')
        row.label(text=str(scene.frame_current))

        layout.separator()
        layout.label(text="My Shortcuts:", icon='KEYFRAME')

        for i, item in enumerate(shortcuts):
            box = layout.box()
            col = box.column(align=True)

            # Row 1: Label + Frames + Remove
            row = col.row(align=True)
            row.prop(item, "label", text="")
            row.prop(item, "frames", text="")
            rem = row.operator("tj.remove_shortcut", text="", icon='REMOVE')
            rem.index = i

            # Row 2: Jump button
            row2 = col.row(align=True)
            direction = "forward" if item.frames >= 0 else "backward"
            icon = 'PLAY' if item.frames >= 0 else 'PLAY_REVERSE'
            op = row2.operator(
                "tj.jump_frames",
                text=f"{'>' if item.frames >= 0 else '<'}  {abs(item.frames)} frames {direction}",
                icon=icon,
            )
            op.frames = item.frames

            # Row 3: Key selection
            sub = col.row(align=True)
            sub.label(text="Key:")
            sub.prop(item, "key", text="")

            # Row 4: Modifier keys
            mod_row = col.row(align=True)
            mod_row.prop(item, "use_ctrl", toggle=True)
            mod_row.prop(item, "use_shift", toggle=True)
            mod_row.prop(item, "use_alt", toggle=True)

            # Active shortcut summary
            if item.key != 'NONE':
                parts = []
                if item.use_ctrl: parts.append("Ctrl")
                if item.use_shift: parts.append("Shift")
                if item.use_alt: parts.append("Alt")
                parts.append(item.key)
                col.label(text="  Active: " + " + ".join(parts), icon='CHECKMARK')

        layout.separator()

        row = layout.row(align=True)
        row.operator("tj.add_shortcut", text="Add Shortcut", icon='ADD')
        row.operator("tj.apply_keymaps", text="Apply", icon='FILE_REFRESH')
        layout.label(text="Press 'Apply' after any key changes!", icon='INFO')


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

classes = (
    TJ_ShortcutItem,
    TJ_OT_JumpFrames,
    TJ_OT_JumpFramesByIndex,
    TJ_OT_AddShortcut,
    TJ_OT_RemoveShortcut,
    TJ_OT_ApplyKeymaps,
    TJ_PT_MainPanel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.tj_shortcuts = CollectionProperty(type=TJ_ShortcutItem)


def unregister():
    unregister_all_keymaps()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.tj_shortcuts


if __name__ == "__main__":
    register()
