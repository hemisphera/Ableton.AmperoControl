import Live
from _Framework.ControlSurface import ControlSurface
from _Framework.InputControlElement import *
from _Framework.ButtonElement import ButtonElement


class AmperoControlRemote(ControlSurface):

    def __init__(self, c_instance):
        ControlSurface.__init__(self, c_instance)
        self.log_message("Ampero Control: Initializing...")
        
        # Enable MIDI input for all channels
        self._suppress_send_midi = True
        self._suppress_session_highlight = True
        
        # Force MIDI input to be accepted
        self._input_ports = None
        self._output_ports = None
        
        self.log_message("Ampero Control: Initialized successfully")

    def can_lock_to_devices(self):
        return False
    
    def suggest_input_port(self):
        return ""
    
    def suggest_output_port(self):
        return ""
    
    def suggest_map_mode(self, cc_no, channel):
        return Live.MidiMap.MapMode.absolute
    
    def supports_pad_translation(self):
        return True
    
    def receive_midi(self, midi_bytes):
        # Process the MIDI immediately without calling parent first
        if len(midi_bytes) >= 3:
            status = midi_bytes[0]
            note = midi_bytes[1]
            velocity = midi_bytes[2]
            channel = status & 0x0F
            
            if (status & 0xF0) == 0x90 and velocity > 0:
                self._on_note_pressed(channel, note, velocity)
                return
            elif (status & 0xF0) == 0x80 or ((status & 0xF0) == 0x90 and velocity == 0):
                return
        
        # Call parent for other MIDI messages
        ControlSurface.receive_midi(self, midi_bytes)
    
    def _on_note_pressed(self, channel, note_number, velocity):
        if note_number == 100:
            # Find the first free slot in the currently selected
            # track (from the bottom up) and start recording into it.
            # this if currently nothing is recording. If something is
            # already recording, stop recording.
            song = self.song()
            track = song.view.selected_track
            
            # Check if anything is currently recording
            is_recording = False
            for clip_slot in track.clip_slots:
                if clip_slot.has_clip and clip_slot.clip.is_recording:
                    clip_slot.stop()
                    is_recording = True
            
            # If nothing was recording, find the first free slot from bottom up
            if not is_recording:
                # Find the last occupied slot
                last_occupied_index = -1
                for i, clip_slot in enumerate(track.clip_slots):
                    if clip_slot.has_clip:
                        last_occupied_index = i
                
                # Start recording in the slot after the last occupied one
                target_index = last_occupied_index + 1
                if target_index < len(track.clip_slots):
                    clip_slot = track.clip_slots[target_index]
                    if not clip_slot.has_clip:
                        clip_slot.fire()

        if note_number == 101:
            # select the next scene. Do not loop around if the last scene is found.
            song = self.song()
            current_scene_index = list(song.scenes).index(song.view.selected_scene)
            if current_scene_index < len(song.scenes) - 1:
                song.view.selected_scene = song.scenes[current_scene_index + 1]

        if note_number == 102:
            # select the previous scene. Do not loop around if the first scene is found.
            song = self.song()
            current_scene_index = list(song.scenes).index(song.view.selected_scene)
            if current_scene_index > 0:
                song.view.selected_scene = song.scenes[current_scene_index - 1]

        if note_number == 103:
            # Stop playback of all slots in all tracks.
            song = self.song()
            for track in song.tracks:
                track.stop_all_clips()

    def build_midi_map(self, midi_map_handle):
        self.log_message("Building MIDI map...")

        try:
            ControlSurface.build_midi_map(self, midi_map_handle)
            script_handle = self._c_instance.handle()

            try:
                Live.MidiMap.forward_midi_note(script_handle, midi_map_handle, 0, 100)
                Live.MidiMap.forward_midi_note(script_handle, midi_map_handle, 0, 101)
                Live.MidiMap.forward_midi_note(script_handle, midi_map_handle, 0, 102)
                Live.MidiMap.forward_midi_note(script_handle, midi_map_handle, 0, 103)
            except Exception as e:
                self.log_message(f"Error forwarding note {note}: {str(e)}")

            self.log_message("MIDI map built successfully")
            
        except Exception as e:
            self.log_message(f"Error in build_midi_map: {str(e)}")
            try:
                ControlSurface.build_midi_map(self, midi_map_handle)
                self.log_message("MIDI map built with fallback method")
            except Exception as e2:
                self.log_message(f"Fallback also failed: {str(e2)}")
    
    def update_display(self):
        pass
    
    def disconnect(self):
        ControlSurface.disconnect(self)


def create_instance(c_instance):
    return AmperoControlRemote(c_instance)