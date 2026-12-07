import bpy
from . import boardorder_utils
import os
import time

class SEQUENCER_OT_add_text_node(bpy.types.Operator):
    """Add a Shot Description node to the sequencer"""
    bl_idname = "sequencer.add_text_node"
    bl_label = "Add Shot Description Node"
    bl_description = "Adds a shot description node to the sequencer timeline"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Get the active sequencer
        sequencer = context.scene.sequence_editor
        if not sequencer:
            self.report({'ERROR'}, "No active sequencer")
            return {'CANCELLED'}
        
        # Get the channel numbers
        description_channel, storyboard_channel = boardorder_utils.get_channels(context)
        if description_channel is None or storyboard_channel is None:
            self.report({'ERROR'}, "Could not establish required channels")
            return {'CANCELLED'}

        # Generate a unique shot name (simplified version)
        shot_name = boardorder_utils.new_shot_name(context) 

        end_frame = boardorder_utils.get_end_frame_of_channel(sequencer, description_channel) 

        # Create a new text datablock
        text_datablock = bpy.data.texts.new(name=f"{shot_name}_description")
        text_datablock.write(shot_name)  # Initialize with the shot name

        # Create a new text strip
        text_strip = sequencer.strips.new_effect(
            name=shot_name,
            type='TEXT',
            frame_start=end_frame,
            length=100,  # Default duration of 100 frames
            channel=description_channel
        )
        text_strip.text = shot_name
        text_strip[f"{shot_name}_description"] = text_datablock

        self.report({'INFO'}, f"Created shot text strip: {shot_name}")
        return {'FINISHED'}

class SEQUENCER_OT_update_text_editor(bpy.types.Operator):
    """Update text editor with selected strip's text"""
    bl_idname = "sequencer.update_text_editor"
    bl_label = "Edit Description"
    bl_description = "Update the active text editor with the selected strip's text"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        sequencer = context.scene.sequence_editor
        if not sequencer:
            self.report({'ERROR'}, "No active sequencer")
            return {'CANCELLED'}

        # Get the active text editor
        text_editor = None
        for area in context.screen.areas:
            if area.type == 'TEXT_EDITOR':
                text_editor = area.spaces.active
                break

        if not text_editor:
            self.report({'ERROR'}, "No active text editor found\nChange one of the areas to a text editor")
            return {'CANCELLED'}

        # Get the selected strip
        selected_strips = [s for s in sequencer.strips if s.select]
        if not selected_strips:
            self.report({'ERROR'}, "No strip selected")
            return {'CANCELLED'}

        # Get the text datablock from the first selected strip
        strip = selected_strips[0]
        if not hasattr(strip, 'text') or not strip.text:
            self.report({'ERROR'}, "Selected strip has no text datablock")
            return {'CANCELLED'}

        # Update the text editor
        shot_name = strip.text
        text_datablock = strip[f"{shot_name}_description"]
        text_editor.text = text_datablock
        return {'FINISHED'}

class SEQUENCER_OT_generate_storyboard_from_text(bpy.types.Operator):
    """Generate storyboard from text description"""
    bl_idname = "sequencer.generate_storyboard_from_text"
    bl_label = "Generate Storyboard"
    bl_description = "Generate a storyboard image from the selected text strip's description"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        sequencer = context.scene.sequence_editor
        if not sequencer:
            self.report({'ERROR'}, "No active sequencer")
            return {'CANCELLED'}

        # Get the selected strip
        selected_strips = [s for s in sequencer.strips if s.select]
        if not selected_strips:
            self.report({'ERROR'}, "No strip selected")
            return {'CANCELLED'}

        strip = selected_strips[0]
        if not hasattr(strip, 'text') or not strip.text:
            self.report({'ERROR'}, "Selected strip has no text datablock")
            return {'CANCELLED'}

        # Get the text description
        shot_name = strip.text
        text_datablock = strip[f"{shot_name}_description"]
        description = text_datablock.as_string()

        image_path = boardorder_utils.generate_image(description)
        while not os.path.exists(image_path):
            time.sleep(1)# wait for the image to be generated
        time.sleep(1) # additional buffer time.

        _, storyboard_channel = boardorder_utils.get_channels(context)
        boardorder_utils.import_image(image_path, storyboard_channel, strip)

        self.report({'INFO'}, f"Generated storyboard for shot: {shot_name}")
        return {'FINISHED'}

class SEQUENCER_PT_text_node_panel(bpy.types.Panel):
    """Panel for planning out shots in the Sequencer"""
    bl_label = "boardorder"
    bl_idname = "SEQUENCER_PT_boardorder_panel"
    bl_space_type = 'SEQUENCE_EDITOR'
    bl_region_type = 'UI'
    bl_category = "boardorder"
    bl_context = "sequencer"

    def draw(self, context):
        layout = self.layout

                # Get the currently selected strip
        sequencer = context.scene.sequence_editor
        selected_strips = [s for s in sequencer.strips if s.select] if sequencer else []

        layout.operator("sequencer.add_text_node")
        layout.operator("sequencer.update_text_editor")
        layout.operator("sequencer.generate_storyboard_from_text")

        # Display text from the last selected Shot Description Node
        layout.label(text="current scene: " + context.scene.name)
        if selected_strips:
            strip = selected_strips[-1]  # Get the last selected strip
            if hasattr(strip, 'text') and strip.text:
                # Get the text datablock
                shot_name = strip.text
                text_datablock = strip.get(shot_name + "_description", None)

                if text_datablock:
                    # Create a box for the text display
                    #box = layout.box()
                    row = layout.row()
                    row.label(text="Shot Description:")
                    text_datablock = strip[f"{shot_name}_description"]
                    description = text_datablock.as_string()
                    row = layout.row()
                    textbox = row.label(text=description )

def register():
    bpy.utils.register_class(SEQUENCER_OT_add_text_node)
    bpy.utils.register_class(SEQUENCER_OT_update_text_editor)
    bpy.utils.register_class(SEQUENCER_OT_generate_storyboard_from_text)
    bpy.utils.register_class(SEQUENCER_PT_text_node_panel)

def unregister():
    bpy.utils.unregister_class(SEQUENCER_OT_add_text_node)
    bpy.utils.unregister_class(SEQUENCER_OT_update_text_editor)
    bpy.utils.unregister_class(SEQUENCER_OT_generate_storyboard_from_text)
    bpy.utils.unregister_class(SEQUENCER_PT_text_node_panel)

if __name__ == "__main__":
    register()
