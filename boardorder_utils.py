import bpy
import string
import random
import time

import os
import json
import uuid
from urllib import request

# Global configuration - can be overridden by environment variables
TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), 'template_z_image_turbo.json')
COMFYUI_LOCATION = os.environ.get('COMFYUI_LOCATION',"" )  # Change this path to where your ComfyUI is installed.
COMFYUI_URL = os.environ.get('COMFYUI_URL', 'http://127.0.0.1:8188/prompt')

def generate_image(description_strip, comfyui_location, storyboard_channel):
    """Generate an image using ComfyUI and return the save path.

    Args:
        prompt (str): The text prompt for image generation

    Returns:
        str: Path to the generated image
    """
    TIMEOUT = 300 #how long to wait for image generation. on my machine zimage turbo usually takes 30Sec. five minutes means something went wrong.

    # Get the text description
    shot_name = description_strip.text
    text_datablock = description_strip[f"{shot_name}_description"]
    prompt = text_datablock.as_string()

    # Load template
    with open(TEMPLATE_PATH, 'r') as file:
        data = json.load(file)

    # Set parameters
    data["57:27"]["inputs"]["text"] = prompt
    data["57:3"]["inputs"]["seed"] = random.randint(1, 999999999999999)

    # Generate unique filename
    unique_id = str(uuid.uuid4())
    data["9"]["inputs"]["filename_prefix"] = unique_id
    save_path = os.path.join(comfyui_location, 'output', f"{unique_id}_00001_.png")


    # Send request to ComfyUI
    p = {"prompt": data}
    data = json.dumps(p).encode('utf-8')
    #req = request.Request(COMFYUI_URL, data=data)
    #request.urlopen(req)
    try:
        req = request.Request(COMFYUI_URL, data=data)
        response = request.urlopen(req)
    except Exception as e:
        return {'ERROR'}, f"couldn't connect to the server: {COMFYUI_URL}"

    wait_time =0
    while not os.path.exists(save_path) and wait_time < TIMEOUT:
        time.sleep(1)# wait for the image to be generated
        wait_time += 1
    time.sleep(1) # additional buffer time.

    img_strip =import_image(save_path, storyboard_channel, description_strip)
    #publishing system integration goes here. publish save_path as a storyboard.
    if img_strip:
        return {'FINISHED'}, f"Generated storyboard for shot: {shot_name}"
    else: 
        return {'ERROR'}, f"couldn't import image {save_path}"


def import_image(image_path, channel, strip):
    """
    Import an image into Blender's sequencer and connect it to the input strip.
    If there's already an image in that channel connected to the strip, it will be removed first.

    Args:
        image_path: Path to the image file
        channel: where to put the image
        strip: description node we are copying.

    Returns:
        The created image strip or None if failed
    """
    # Get the current sequencer
    scene = bpy.context.scene
    sequencer = scene.sequence_editor

    if not sequencer:
        print("No sequencer found in current scene")
        return None

    # Get start and end frames from the strip node
    frame_start = strip.left_handle
    frame_end = strip.right_handle

    # Check for existing image strip in the same channel connected to this strip
    existing_strip = None
    for connected_strip in strip.connections:
        if (connected_strip.channel == channel and
            connected_strip.type == 'IMAGE'):
            existing_strip = connected_strip
            break

    # Remove existing image strip if found
    if existing_strip:
        sequencer.active_strip = existing_strip
        bpy.ops.sequencer.delete()

    # Create a new image strip
    try:
        img_strip = sequencer.strips.new_image(
            name=os.path.basename(image_path),
            filepath=image_path,
            channel=channel,
            frame_start=int(frame_start)
        )

        # Set the duration of the image strip
        img_strip.duration = int(frame_end - frame_start)

        # Connect the image strip to the input strip
        
        #img_strip.connections.new(strip)
        connect_strips(img_strip, strip)

        print(f"Successfully imported {image_path} to channel '{channel}' "
              f"at frames {frame_start}-{frame_end}")
        return img_strip

    except Exception as e:
        print(f"Failed to import {image_path}: {str(e)}")
        return None

def get_end_frame_of_channel(sequencer, channel_index):
    """Find the end frame of all strips in the specified channel"""
    end_frame = 0
    for strip in sequencer.strips:
        if strip.channel == channel_index:
            end_frame = max(end_frame, strip.frame_final_end)
    return end_frame

def get_channels(context):
    """Find or create named channels for shot descriptions and storyboards.

    Returns:
        tuple: (shot_description_channel, storyboard_channel) or (None, None) if failed
    """
    sequencer = context.scene.sequence_editor
    if not sequencer:
        return (None, None)

    # Channel names
    SHOT_CHANNEL_NAME = "Shot Descriptions"
    STORYBOARD_CHANNEL_NAME = "Storyboards"

    # Find existing named channels
    description_channel = None
    storyboard_channel = None

    for channel in sequencer.channels:
        if channel.name == SHOT_CHANNEL_NAME:
            description_channel = channel
        elif channel.name == STORYBOARD_CHANNEL_NAME:
            storyboard_channel = channel

    # If channels don't exist, find empty channels
    if description_channel is None or storyboard_channel is None:
        # Get all channel indices that have strips
        used_channels = {strip.channel for strip in sequencer.strips}

        # Get all available channel indices
        all_channels = {channel.number for channel in sequencer.channels}

        # Find empty channels (those not in used_channels)
        empty_channels = [channel for channel in sequencer.channels
                         if channel.number not in used_channels and channel.number != 0]

        # Need at least 2 empty channels
        if len(empty_channels) < 2:
            return (None, None)

        # Sort by channel number to get the lowest numbers
        empty_channels.sort(key=lambda c: c.number)

        # Assign empty channels
        if description_channel is None:
            description_channel = empty_channels[0]
            description_channel.name = SHOT_CHANNEL_NAME

        if storyboard_channel is None:
            storyboard_channel = empty_channels[1]
            storyboard_channel.name = STORYBOARD_CHANNEL_NAME


    return (description_channel.number, storyboard_channel.number)


def new_shot_name(context):
    """Generate a new unique shot name based on existing shots in the description channel.

    Args:
        context: Blender context

    Returns:
        str: A new unique shot name
    """
    sequencer = context.scene.sequence_editor
    if not sequencer:
        return None

    # Get the description channel number
    description_channel, _ = get_channels(context)
    if description_channel is None:
        return None

    # Get all existing shot names from the description channel
    existing_shots = []
    for strip in sequencer.strips:
        if strip.channel == description_channel and hasattr(strip, 'name'):
            # Extract just the shot code (e.g., "SHOT_ABC" -> "ABC")
            shot_name = strip.name
            if shot_name.startswith("SHOT_"):
                shot_code = shot_name[5:]  # Remove "SHOT_" prefix
                existing_shots.append(shot_code)

    # Generate a new unique shot name
    new_shot_code = get_unique_shot_name(existing_shots)
    return new_shot_code

def get_unique_shot_name(existing_shots):
    name_length = 3
    alphabet = list(string.ascii_uppercase)
    trimmed_shots = existing_shots[:]
    new_shot_code = [''] * name_length
    def create_unique_letters_array(shots, pos):
        letters_at_pos = [shot[pos] for shot in shots if pos < len(shot)]
        return list(set(alphabet) - set(letters_at_pos))

    while '' in new_shot_code:
        unique_letter_options = {}
        # Calculate the number of options at each position
        for pos in range(name_length):
            if new_shot_code[pos] == '':
                unique_letters_at_pos = create_unique_letters_array(trimmed_shots, pos)
                unique_letter_options[pos] = len(unique_letters_at_pos)
        # Find the position with the most options
        best_pos = max(unique_letter_options, key=unique_letter_options.get) if unique_letter_options else None
        if best_pos is not None and unique_letter_options[best_pos] > 0:
            # Pick a letter from the position with most options
            chosen_letter = random.choice(create_unique_letters_array(trimmed_shots, best_pos))
            new_shot_code[best_pos] = chosen_letter
            # Trim shots to only those that match up to this point in the code
            trimmed_shots = [shot for shot in trimmed_shots if (shot[:best_pos+1] == new_shot_code[:best_pos+1])]
        else:
            # If there are more than one empty slots, pick a random position and letter
            if new_shot_code.count('')> 1:
                random_pos = random.choice([pos for pos in range(name_length) if new_shot_code[pos] == ''])
                random_letter = random.choice(alphabet)
                new_shot_code[random_pos] = random_letter

                # Trim shots to only those that match up to this point in the code
                trimmed_shots = [shot for shot in trimmed_shots if (shot[:random_pos+1] == new_shot_code[:random_pos+1])]
            else:
                raise Exception("No available letters for new shot name")

    return ''.join(new_shot_code)


def connect_strips(strip_a, strip_b, *, scene=None, area=None):
    scene = scene or bpy.context.scene
    editor = scene.sequence_editor
    if editor is None:
        raise ValueError("The scene has no sequence editor")

    # Find a Sequencer area if one wasn't supplied.
    if area is None:
        area = next(
            (a for a in bpy.context.screen.areas
             if a.type == "SEQUENCE_EDITOR"),
            None,
        )
    if area is None:
        raise RuntimeError("A Sequencer area is required for this operator")

    region = next((r for r in area.regions if r.type == "WINDOW"), None)
    if region is None:
        raise RuntimeError("Could not find the Sequencer window region")

    # Preserve selection so this helper doesn't alter the user's selection.
    strips = list(editor.strips)  # Blender 4.x+
    old_selection = {strip: strip.select for strip in strips}

    try:
        for strip in strips:
            strip.select = False
        strip_a.select = True
        strip_b.select = True

        with bpy.context.temp_override(
            scene=scene,
            area=area,
            region=region,
        ):
            if not bpy.ops.sequencer.connect.poll():
                raise RuntimeError("The sequencer connect operator cannot run here")
            return bpy.ops.sequencer.connect(toggle=True)
    finally:
        for strip, selected in old_selection.items():
            strip.select = selected
