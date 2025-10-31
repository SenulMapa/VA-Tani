import os
import subprocess
import webbrowser
import pyautogui
import pvporcupine
import pyaudio
import pyttsx3
import speech_recognition as sr
import numpy as np
from datetime import datetime, timedelta
from groq import Groq
import time
import winsound
import joblib
import warnings
import csv
from sklearn.exceptions import InconsistentVersionWarning
import re
import ctypes
import psutil
import threading
import json
from pathlib import Path

# -------------------- Suppress warnings --------------------
warnings.filterwarnings("ignore", category=InconsistentVersionWarning)

# -------------------- Initialize TTS --------------------
txtSpeechEngine = pyttsx3.init()
voices = txtSpeechEngine.getProperty('voices')
if len(voices) > 1:
    txtSpeechEngine.setProperty('voice', voices[1].id)

def talkBack(text):
    print(f"Assistant: {text}")
    txtSpeechEngine.say(text)
    txtSpeechEngine.runAndWait()

# -------------------- Groq LLM --------------------
client = Groq(api_key="YOUR_GROQ_API_KEY")  # Replace with your actual key

def UsingLLM(prompt):
    try:
        chatCompletion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama3-8b-8192",
        )
        response = chatCompletion.choices[0].message.content
        print(f"LLM Response: {response}")
        short_response = response.split('.')[0] + '.' if '.' in response else response[:100]
        talkBack(short_response)
    except Exception as e:
        print(f"LLM Error: {e}")
        talkBack("Sorry, I encountered an error.")

# -------------------- Enhanced Music Player --------------------
class MusicPlayer:
    def __init__(self):
        self.is_playing = False
        self.current_process = None
        self.music_apps_priority = [
            {
                "name": "Spotify",
                "commands": ["spotify:", "start spotify:", "Spotify.exe"],
                "test_command": "where spotify",
                "process_name": "Spotify.exe",
                "play_shortcut": ['ctrl', 'shift', '.']
            },
            {
                "name": "Windows Media Player", 
                "commands": ["wmplayer", "%ProgramFiles(x86)%\\Windows Media Player\\wmplayer.exe"],
                "test_command": "where wmplayer",
                "process_name": "wmplayer.exe",
                "play_shortcut": ['ctrl', 'p']
            },
            {
                "name": "Groove Music",
                "commands": ["start ms-music:"],
                "test_command": "powershell Get-AppxPackage *ZuneMusic*",
                "process_name": "Music.UI.exe",
                "play_shortcut": ['space']
            },
            {
                "name": "VLC Media Player",
                "commands": ["vlc", "start vlc"],
                "test_command": "where vlc",
                "process_name": "vlc.exe",
                "play_shortcut": ['space']
            },
            {
                "name": "YouTube Music",
                "commands": ["https://music.youtube.com"],
                "is_web": True
            },
            {
                "name": "YouTube",
                "commands": ["https://www.youtube.com"],
                "is_web": True
            }
        ]
    
    def is_app_installed(self, app_info):
        try:
            if "test_command" in app_info:
                result = subprocess.run(app_info["test_command"], shell=True, 
                                      capture_output=True, text=True, timeout=5)
                return result.returncode == 0
            return True
        except:
            return False
    
    def get_installed_music_apps(self):
        installed_apps = []
        for app in self.music_apps_priority:
            if self.is_app_installed(app):
                installed_apps.append(app)
                print(f"Found installed app: {app['name']}")
        return installed_apps
    
    def play_music(self, source=None):
        try:
            self.stop_music()
            installed_apps = self.get_installed_music_apps()
            
            if not installed_apps:
                talkBack("No music apps found, opening YouTube")
                webbrowser.open("https://www.youtube.com")
                self.is_playing = True
                return True
            
            for app_info in installed_apps:
                try:
                    app_name = app_info["name"]
                    
                    if app_info.get("is_web", False):
                        talkBack(f"Opening {app_name}")
                        webbrowser.open(app_info["commands"][0])
                        self.is_playing = True
                        return True
                    else:
                        talkBack(f"Starting {app_name}")
                        command = app_info["commands"][0]
                        
                        if app_name == "Spotify":
                            os.system("start spotify:")
                        elif app_name == "Windows Media Player":
                            os.system("start wmplayer")
                        elif app_name == "Groove Music":
                            os.system("start ms-music:")
                        elif app_name == "VLC Media Player":
                            os.system("start vlc")
                        
                        time.sleep(3)
                        
                        if "play_shortcut" in app_info:
                            if len(app_info["play_shortcut"]) == 1:
                                pyautogui.press(app_info["play_shortcut"][0])
                            else:
                                pyautogui.hotkey(*app_info["play_shortcut"])
                        
                        self.is_playing = True
                        print(f"Successfully started {app_name}")
                        return True
                        
                except Exception as e:
                    print(f"Failed to start {app_info['name']}: {e}")
                    continue
            
            talkBack("Opening YouTube")
            webbrowser.open("https://www.youtube.com")
            self.is_playing = True
            return True
            
        except Exception as e:
            print(f"Error playing music: {e}")
            talkBack("Sorry, I couldn't start any music player")
            return False
    
    def stop_music(self):
        try:
            pyautogui.press('stop')
            music_processes = ["Spotify.exe", "wmplayer.exe", "vlc.exe", "Music.UI.exe"]
            for process in music_processes:
                os.system(f"taskkill /f /im {process} 2>nul")
            self.is_playing = False
            return True
        except Exception as e:
            print(f"Error stopping music: {e}")
            return False
    
    def play_specific_song(self, song_name):
        try:
            installed_apps = self.get_installed_music_apps()
            spotify_installed = any(app["name"] == "Spotify" for app in installed_apps)
            
            if spotify_installed:
                os.system("start spotify:")
                time.sleep(5)
                pyautogui.hotkey('ctrl', 'l')
                time.sleep(0.5)
                pyautogui.write(song_name, interval=0.05)
                time.sleep(1)
                pyautogui.press('enter')
                time.sleep(2)
                pyautogui.press('enter')
                return True
            else:
                talkBack(f"Searching for {song_name} on YouTube")
                search_url = f"https://www.youtube.com/results?search_query={song_name.replace(' ', '+')}"
                webbrowser.open(search_url)
                return True
                
        except Exception as e:
            print(f"Error playing specific song: {e}")
            return False

    def pause_music(self):
        try:
            pyautogui.press('playpause')
            return True
        except Exception as e:
            print(f"Error pausing music: {e}")
            return False

    def next_track(self):
        try:
            pyautogui.press('nexttrack')
            return True
        except Exception as e:
            print(f"Error skipping track: {e}")
            return False

music_player = MusicPlayer()

# -------------------- Enhanced App Opening Function --------------------
def system_open_app(app_name=""):
    try:
        # If no app name provided, use default
        if not app_name or app_name == "notepad":
            app_name = "notepad"
        
        app_name_lower = app_name.lower()
        
        # Enhanced app commands with better matching
        app_commands = {
            "spotify": "start spotify:",
            "music": "start ms-music:", 
            "youtube": "start https://youtube.com",
            "chrome": "start chrome",
            "notepad": "notepad", 
            "calculator": "calc", 
            "paint": "mspaint",
            "vlc": "vlc", 
            "media player": "wmplayer", 
            "word": "winword",
            "excel": "excel", 
            "powerpoint": "powerpnt", 
            "file explorer": "explorer",
            "photoshop": "photoshop",
            "visual studio": "devenv",
            "code": "code",
            "whatsapp": "whatsapp",
            "discord": "discord",
            "teams": "teams",
            "zoom": "zoom"
        }
        
        # Try exact matches first
        for key, command in app_commands.items():
            if key == app_name_lower:
                os.system(command)
                talkBack(f"Opening {key}")
                return True
        
        # Try partial matches
        for key, command in app_commands.items():
            if key in app_name_lower:
                os.system(command)
                talkBack(f"Opening {key}")
                return True
        
        # Final fallback - try to start the app directly
        os.system(f"start {app_name}")
        talkBack(f"Opening {app_name}")
        return True
        
    except Exception as e:
        print(f"Error opening app {app_name}: {e}")
        talkBack(f"Sorry, I couldn't open {app_name}")
        return False

# -------------------- COMPLETE System Command Functions --------------------

def system_close_app(app_name="notepad"):
    try:
        os.system(f"taskkill /im {app_name}.exe /f")
        talkBack(f"Closed {app_name}")
        return True
    except Exception as e:
        print(f"Error closing app: {e}")
        return False

def system_switch_app(app_name=""):
    return system_open_app(app_name)

def system_open_file(file_path=""):
    try:
        if file_path and os.path.exists(file_path):
            os.startfile(file_path)
        else:
            os.system("start .")
        talkBack("Opening file")
        return True
    except Exception as e:
        print(f"Error opening file: {e}")
        return False

def system_open_folder(path=""):
    try:
        if path and os.path.exists(path):
            os.startfile(path)
        else:
            os.system("explorer .")
        talkBack("Opening folder")
        return True
    except Exception as e:
        print(f"Error opening folder: {e}")
        return False

# System Navigation
def system_open_settings():
    os.system("start ms-settings:")
    talkBack("Opening settings")
    return True

def system_open_task_manager():
    subprocess.Popen("taskmgr.exe")
    talkBack("Opening task manager")
    return True

def system_open_control_panel():
    os.system("control")
    talkBack("Opening control panel")
    return True

def system_open_file_explorer():
    os.system("explorer")
    talkBack("Opening file explorer")
    return True

def system_open_start_menu():
    pyautogui.press('win')
    talkBack("Opening start menu")
    return True

def system_open_command_prompt():
    os.system("start cmd")
    talkBack("Opening command prompt")
    return True

def system_open_registry_editor():
    os.system("regedit")
    talkBack("Opening registry editor")
    return True

# Audio Control
def system_adjust_volume(level=5):
    try:
        if level > 0:
            pyautogui.press('volumeup', presses=abs(level))
            talkBack(f"Volume increased")
        else:
            pyautogui.press('volumedown', presses=abs(level))
            talkBack(f"Volume decreased")
        return True
    except Exception as e:
        print(f"Error adjusting volume: {e}")
        return False

def system_increase_volume():
    return system_adjust_volume(5)

def system_decrease_volume():
    return system_adjust_volume(-5)

def system_mute_volume():
    pyautogui.press('volumemute')
    talkBack("Volume muted")
    return True

def system_select_output_device():
    os.system("start ms-settings:sound")
    talkBack("Opening sound settings")
    return True

def system_toggle_mic_mute():
    talkBack("Microphone mute toggle not implemented")
    return True

# Media Control
def system_play_media():
    success = music_player.play_music()
    if success:
        talkBack("Playing music")
    return success

def system_pause_media():
    success = music_player.pause_music()
    if success:
        talkBack("Media paused")
    return success

def system_stop_media():
    success = music_player.stop_music()
    if success:
        talkBack("Music stopped")
    return success

def system_skip_media():
    success = music_player.next_track()
    if success:
        talkBack("Skipping track")
    return success

def system_open_media_player():
    return music_player.play_music()

# Display & Appearance
def system_adjust_brightness(level=50):
    try:
        os.system(f"powershell (Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})")
        talkBack(f"Brightness set to {level}%")
        return True
    except:
        talkBack("Brightness control requires administrator privileges")
        return False

def system_change_resolution(width=1920, height=1080):
    talkBack("Resolution change requires advanced system access")
    return True

def system_toggle_dark_mode():
    os.system("start ms-settings:colors")
    talkBack("Opening appearance settings")
    return True

def system_turn_off_display():
    ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2)
    talkBack("Display turned off")
    return True

def system_toggle_night_light():
    os.system("start ms-settings:nightlight")
    talkBack("Opening night light settings")
    return True

def system_toggle_tablet_mode():
    os.system("start ms-settings:tabletmode")
    talkBack("Opening tablet mode settings")
    return True

def system_change_wallpaper():
    os.system("start ms-settings:personalization-background")
    talkBack("Opening wallpaper settings")
    return True

# System Power Management
def system_shutdown():
    talkBack("Shutting down in 5 seconds")
    os.system("shutdown /s /t 5")
    return True

def system_restart():
    talkBack("Restarting in 5 seconds")
    os.system("shutdown /r /t 5")
    return True

def system_sleep():
    talkBack("Putting system to sleep")
    os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
    return True

def system_hibernate():
    os.system("shutdown /h")
    talkBack("Hibernating system")
    return True

def system_lock():
    ctypes.windll.user32.LockWorkStation()
    talkBack("System locked")
    return True

def system_sign_out():
    os.system("shutdown /l")
    talkBack("Signing out")
    return True

# Screenshot & Recording
def system_take_screenshot():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"screenshot_{timestamp}.png"
    pyautogui.screenshot().save(filename)
    talkBack("Screenshot taken")
    return True

def system_record_screen():
    talkBack("Screen recording requires additional software")
    return True

# Notes & Reminders
def system_create_note():
    os.system("start notepad")
    talkBack("Opening notepad")
    return True

def system_create_reminder(seconds=30, message="Reminder!"):
    def reminder():
        time.sleep(seconds)
        winsound.Beep(1000, 1000)
        talkBack(message)
    
    threading.Thread(target=reminder, daemon=True).start()
    talkBack(f"Reminder set for {seconds} seconds")
    return True

def system_open_calendar():
    os.system("start outlookcal:")
    talkBack("Opening calendar")
    return True

def system_schedule_task():
    os.system("taskschd.msc")
    talkBack("Opening task scheduler")
    return True

# Web & Network
def system_open_website(url="google.com"):
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    webbrowser.open(url)
    talkBack(f"Opening {url}")
    return True

def system_search_web(query=""):
    webbrowser.open(f"https://www.google.com/search?q={query}")
    talkBack(f"Searching for {query}")
    return True

def system_clear_browser_cache():
    talkBack("Please clear browser cache from browser settings")
    return True

def system_toggle_vpn():
    talkBack("VPN control requires specific VPN software")
    return True

def system_toggle_wifi():
    os.system("start ms-settings:network-wifi")
    talkBack("Opening WiFi settings")
    return True

def system_toggle_bluetooth():
    os.system("start ms-settings:bluetooth")
    talkBack("Opening Bluetooth settings")
    return True

# System Monitoring & Diagnostics
def system_check_battery():
    try:
        battery = psutil.sensors_battery()
        if battery:
            percent = round(battery.percent)
            plugged = "plugged in" if battery.power_plugged else "on battery"
            talkBack(f"Battery is at {percent} percent and {plugged}")
        else:
            talkBack("Battery information not available")
        return True
    except Exception as e:
        print(f"Error checking battery: {e}")
        return False

def system_check_storage():
    try:
        usage = psutil.disk_usage('/')
        free_gb = round(usage.free / (1024**3), 1)
        total_gb = round(usage.total / (1024**3), 1)
        talkBack(f"You have {free_gb} GB free out of {total_gb} GB total")
        return True
    except Exception as e:
        print(f"Error checking storage: {e}")
        return False

def system_check_cpu_usage():
    try:
        usage = psutil.cpu_percent(interval=1)
        talkBack(f"CPU usage is {usage:.1f} percent")
        return True
    except Exception as e:
        print(f"Error checking CPU usage: {e}")
        return False

def system_check_ram_usage():
    try:
        memory = psutil.virtual_memory()
        used_gb = round(memory.used / (1024**3), 1)
        total_gb = round(memory.total / (1024**3), 1)
        talkBack(f"RAM usage is {memory.percent:.1f} percent")
        return True
    except Exception as e:
        print(f"Error checking RAM usage: {e}")
        return False

def system_clear_temp_files():
    try:
        temp_dir = os.environ.get('TEMP', '')
        if temp_dir:
            os.system(f'del /q/f/s "{temp_dir}\\*"')
            talkBack("Temporary files cleared")
            return True
        return False
    except Exception as e:
        print(f"Error clearing temp files: {e}")
        return False

def system_run_diagnostics():
    os.system("perfmon /report")
    talkBack("Running performance diagnostics")
    return True

def system_manage_battery_saver():
    os.system("start ms-settings:batterysaver")
    talkBack("Opening battery saver settings")
    return True

def system_run_defragmenter():
    os.system("defrag C: /U /V")
    talkBack("Running disk defragmenter")
    return True

def system_open_disk_cleanup():
    os.system("cleanmgr")
    talkBack("Opening disk cleanup")
    return True

def system_open_disk_management():
    os.system("diskmgmt.msc")
    talkBack("Opening disk management")
    return True

def system_open_event_viewer():
    os.system("eventvwr")
    talkBack("Opening event viewer")
    return True

def system_restore_system():
    os.system("rstrui")
    talkBack("Opening system restore")
    return True

def system_open_backup_settings():
    os.system("control /name Microsoft.BackupAndRestore")
    talkBack("Opening backup settings")
    return True

def system_open_pen_settings():
    os.system("start ms-settings:pen")
    talkBack("Opening pen settings")
    return True

def system_open_touchpad_settings():
    os.system("start ms-settings:devices-touchpad")
    talkBack("Opening touchpad settings")
    return True

def system_open_mouse_settings():
    os.system("main.cpl")
    talkBack("Opening mouse settings")
    return True

def system_open_power_options():
    os.system("powercfg.cpl")
    talkBack("Opening power options")
    return True

def system_toggle_dev_mode():
    os.system("start ms-settings:developers")
    talkBack("Opening developer settings")
    return True

def system_run_terminal_command(command="echo Hello"):
    os.system(f"start cmd /k {command}")
    talkBack("Running terminal command")
    return True

def system_open_defender():
    os.system("start windowsdefender:")
    talkBack("Opening Windows Defender")
    return True

def system_open_windows_security():
    os.system("start windowsdefender:")
    talkBack("Opening Windows Security")
    return True

def system_toggle_firewall():
    os.system("wf.msc")
    talkBack("Opening firewall settings")
    return True

def system_open_device_manager():
    os.system("devmgmt.msc")
    talkBack("Opening device manager")
    return True

def system_open_task_scheduler():
    os.system("taskschd.msc")
    talkBack("Opening task scheduler")
    return True

def system_manage_user_accounts():
    os.system("netplwiz")
    talkBack("Opening user accounts")
    return True

def system_open_performance_monitor():
    os.system("perfmon")
    talkBack("Opening performance monitor")
    return True

def system_manage_notifications():
    os.system("start ms-settings:notifications")
    talkBack("Opening notification settings")
    return True

def system_create_backup():
    os.system("control /name Microsoft.BackupAndRestore")
    talkBack("Opening backup and restore")
    return True

# -------------------- Speech Recognition --------------------
def speechRec():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        print("Listening for command...")
        try:
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=10)
            command = recognizer.recognize_google(audio)
            print(f"You said: {command}")
            return command.lower()
        except sr.WaitTimeoutError:
            talkBack("Listening timed out.")
            return None
        except sr.UnknownValueError:
            talkBack("Sorry, I didn't catch that.")
            return None
        except sr.RequestError as e:
            talkBack(f"Recognition service error: {e}")
            return None

# -------------------- Load Intent Classifier --------------------
def load_model():
    try:
        model = joblib.load("intent_classifier.pkl")
        print("ML model loaded successfully")
        return model
    except FileNotFoundError:
        print("Intent classifier model not found. Using keyword matching only.")
        return None
    except Exception as e:
        print(f"Error loading model: {e}")
        return None

model = load_model()

# -------------------- Enhanced Intent Detection --------------------
def detect_intent_keywords(command):
    command_lower = command.lower()
    
    # Music & Media
    if any(word in command_lower for word in ['play music', 'start music', 'some music']):
        return "system_play_media"
    elif any(word in command_lower for word in ['stop music', 'pause music']):
        return "system_stop_media"
    elif any(word in command_lower for word in ['next song', 'skip track']):
        return "system_skip_media"
    elif 'play' in command_lower and any(word in command_lower for word in ['song', 'track', 'music']):
        return "system_play_media"
    
    # Volume
    elif any(word in command_lower for word in ['volume up', 'increase volume', 'louder']):
        return "system_increase_volume"
    elif any(word in command_lower for word in ['volume down', 'decrease volume', 'quieter']):
        return "system_decrease_volume"
    elif 'mute' in command_lower:
        return "system_mute_volume"
    
    # System
    elif any(word in command_lower for word in ['shutdown', 'turn off computer']):
        return "system_shutdown"
    elif any(word in command_lower for word in ['restart', 'reboot']):
        return "system_restart"
    elif any(word in command_lower for word in ['lock', 'lock computer']):
        return "system_lock"
    elif any(word in command_lower for word in ['sleep', 'suspend']):
        return "system_sleep"
    
    # Apps - Special handling for app names
    elif any(word in command_lower for word in ['open ', 'launch ', 'start ']):
        # Extract app name from command
        if 'spotify' in command_lower:
            return "system_open_app:spotify"
        elif 'notepad' in command_lower:
            return "system_open_app:notepad"
        elif 'calculator' in command_lower:
            return "system_open_app:calculator"
        elif 'chrome' in command_lower:
            return "system_open_app:chrome"
        elif 'music' in command_lower and 'play' not in command_lower:
            return "system_open_app:music"
        else:
            # Generic app opening
            return "system_open_app"
    
    # Screenshot
    elif any(word in command_lower for word in ['screenshot', 'capture screen']):
        return "system_take_screenshot"
    
    # System info
    elif any(word in command_lower for word in ['battery', 'power level']):
        return "system_check_battery"
    elif any(word in command_lower for word in ['storage', 'disk space']):
        return "system_check_storage"
    elif any(word in command_lower for word in ['cpu', 'processor']):
        return "system_check_cpu_usage"
    elif any(word in command_lower for word in ['memory', 'ram']):
        return "system_check_ram_usage"
    
    return None

# -------------------- COMPLETE System Intent Map --------------------
system_intents = {
    "system_open_app": lambda app="": system_open_app_wrapper(app),
    "system_close_app": lambda app="notepad": system_close_app(app),
    "system_switch_app": lambda app="": system_switch_app(app),
    "system_open_file": system_open_file,
    "system_open_folder": system_open_folder,
    "system_open_settings": system_open_settings,
    "system_open_task_manager": system_open_task_manager,
    "system_open_control_panel": system_open_control_panel,
    "system_open_file_explorer": system_open_file_explorer,
    "system_open_start_menu": system_open_start_menu,
    "system_open_command_prompt": system_open_command_prompt,
    "system_open_registry_editor": system_open_registry_editor,
    "system_adjust_volume": lambda level=5: system_adjust_volume(level),
    "system_increase_volume": system_increase_volume,
    "system_decrease_volume": system_decrease_volume,
    "system_mute_volume": system_mute_volume,
    "system_select_output_device": system_select_output_device,
    "system_toggle_mic_mute": system_toggle_mic_mute,
    "system_play_media": system_play_media,
    "system_pause_media": system_pause_media,
    "system_stop_media": system_stop_media,
    "system_skip_media": system_skip_media,
    "system_open_media_player": system_open_media_player,
    "system_adjust_brightness": lambda level=50: system_adjust_brightness(level),
    "system_change_resolution": system_change_resolution,
    "system_toggle_dark_mode": system_toggle_dark_mode,
    "system_turn_off_display": system_turn_off_display,
    "system_toggle_night_light": system_toggle_night_light,
    "system_toggle_tablet_mode": system_toggle_tablet_mode,
    "system_change_wallpaper": system_change_wallpaper,
    "system_shutdown": system_shutdown,
    "system_restart": system_restart,
    "system_sleep": system_sleep,
    "system_hibernate": system_hibernate,
    "system_lock": system_lock,
    "system_sign_out": system_sign_out,
    "system_take_screenshot": system_take_screenshot,
    "system_record_screen": system_record_screen,
    "system_create_note": system_create_note,
    "system_create_reminder": lambda: system_create_reminder(30, "Your reminder!"),
    "system_open_calendar": system_open_calendar,
    "system_schedule_task": system_schedule_task,
    "system_open_website": lambda url="google.com": system_open_website(url),
    "system_search_web": lambda query="": system_search_web(query),
    "system_clear_browser_cache": system_clear_browser_cache,
    "system_toggle_vpn": system_toggle_vpn,
    "system_toggle_wifi": system_toggle_wifi,
    "system_toggle_bluetooth": system_toggle_bluetooth,
    "system_check_battery": system_check_battery,
    "system_check_storage": system_check_storage,
    "system_check_cpu_usage": system_check_cpu_usage,
    "system_check_ram_usage": system_check_ram_usage,
    "system_clear_temp_files": system_clear_temp_files,
    "system_run_diagnostics": system_run_diagnostics,
    "system_manage_battery_saver": system_manage_battery_saver,
    "system_run_defragmenter": system_run_defragmenter,
    "system_open_disk_cleanup": system_open_disk_cleanup,
    "system_open_disk_management": system_open_disk_management,
    "system_open_event_viewer": system_open_event_viewer,
    "system_restore_system": system_restore_system,
    "system_open_backup_settings": system_open_backup_settings,
    "system_open_pen_settings": system_open_pen_settings,
    "system_open_touchpad_settings": system_open_touchpad_settings,
    "system_open_mouse_settings": system_open_mouse_settings,
    "system_open_power_options": system_open_power_options,
    "system_toggle_dev_mode": system_toggle_dev_mode,
    "system_run_terminal_command": lambda cmd="echo Hello": system_run_terminal_command(cmd),
    "system_open_defender": system_open_defender,
    "system_open_windows_security": system_open_windows_security,
    "system_toggle_firewall": system_toggle_firewall,
    "system_open_device_manager": system_open_device_manager,
    "system_open_task_scheduler": system_open_task_scheduler,
    "system_manage_user_accounts": system_manage_user_accounts,
    "system_open_performance_monitor": system_open_performance_monitor,
    "system_manage_notifications": system_manage_notifications,
    "system_create_backup": system_create_backup,
}

# -------------------- App Opening Wrapper --------------------
def system_open_app_wrapper(app_name=""):
    """Wrapper that handles app name extraction from command"""
    # If app_name is empty, try to extract from the original command
    if not app_name or app_name == "notepad":
        return True  # Let the main function handle this
    
    return system_open_app(app_name)

# -------------------- Phonebook for Websites --------------------
def load_phonebook():
    phonebook = {
        "google": "https://google.com", "youtube": "https://youtube.com",
        "facebook": "https://facebook.com", "amazon": "https://amazon.com",
        "github": "https://github.com", "wikipedia": "https://wikipedia.org",
        "twitter": "https://twitter.com", "instagram": "https://instagram.com",
        "reddit": "https://reddit.com", "netflix": "https://netflix.com",
        "gmail": "https://gmail.com", "outlook": "https://outlook.com"
    }
    return phonebook

phonebook = load_phonebook()

def open_from_phonebook(command):
    command = command.lower()
    for keyword, url in phonebook.items():
        if re.search(rf'\b{re.escape(keyword)}\b', command):
            system_open_website(url)
            return True
    return False

# -------------------- Command Classification --------------------
def is_system_command(user_command):
    if any(word in user_command.lower() for word in ['music', 'song', 'play', 'stop music', 'pause music']):
        return True
    
    if open_from_phonebook(user_command):
        return True
    
    if detect_intent_keywords(user_command):
        return True
    
    if model:
        try:
            predicted_intent = model.predict([user_command])[0]
            if predicted_intent.startswith('system_'):
                return True
        except Exception as e:
            print(f"Model prediction error: {e}")
    
    return False

# -------------------- Perform Command --------------------
def perform_command_v2(user_command):
    if not user_command:
        return

    print(f"Processing command: {user_command}")

    # Handle music commands specifically first
    if any(word in user_command.lower() for word in ['music', 'song', 'play']):
        if 'stop' in user_command.lower() or 'pause' in user_command.lower():
            system_stop_media()
        elif 'play' in user_command.lower():
            song_match = re.search(r'play\s+(.+)', user_command.lower())
            if song_match and not any(word in song_match.group(1) for word in ['music', 'song', 'some']):
                song_name = song_match.group(1)
                music_player.play_specific_song(song_name)
            else:
                system_play_media()
        return

    # Check if this is a system command
    if is_system_command(user_command):
        print("This is a system command")
        
        predicted_intent = None
        if model:
            try:
                predicted_intent = model.predict([user_command])[0]
                print(f"ML Predicted Intent: {predicted_intent}")
            except Exception as e:
                print(f"Model prediction error: {e}")
        
        if not predicted_intent or not predicted_intent.startswith('system_'):
            predicted_intent = detect_intent_keywords(user_command)
            print(f"Keyword Detected Intent: {predicted_intent}")
        
        # Special handling for app opening with specific app names
        if predicted_intent and "system_open_app:" in predicted_intent:
            # Extract app name from the intent
            app_name = predicted_intent.split(":")[1]
            system_open_app(app_name)
        elif predicted_intent and predicted_intent == "system_open_app":
            # Extract app name from the original command
            app_match = re.search(r'(?:open|launch|start)\s+(.+)', user_command.lower())
            if app_match:
                app_name = app_match.group(1).strip()
                system_open_app(app_name)
            else:
                system_open_app()  # Use default
        elif predicted_intent and predicted_intent in system_intents:
            try:
                system_intents[predicted_intent]()
            except Exception as e:
                print(f"Error executing system command: {e}")
                talkBack("Sorry, I couldn't execute that command")
        else:
            talkBack("I understand you want a system action, let me help")
            UsingLLM(user_command)
    
    else:
        print("This is NOT a system command - using LLM")
        talkBack("Let me help you with that")
        UsingLLM(user_command)

# -------------------- Main Wake Word Loop --------------------
def main():
    porcupine = None
    audio_stream = None
    pa = None
    
    try:
        porcupine = pvporcupine.create(
            access_key="BC/lCgYTs5GTpVEE0zxe8JTOtZozAQjCYJTqtmXNgi5COqUgr7deow==",
            keyword_paths=[r"Hey-Tani_en_windows_v3_0_0.ppn"]
        )
        pa = pyaudio.PyAudio()
        audio_stream = pa.open(
            rate=porcupine.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=porcupine.frame_length
        )

        print("Listening for wake word...")
        talkBack("System assistant ready with full functionality!")

        while True:
            pcm = audio_stream.read(porcupine.frame_length)
            pcm = np.frombuffer(pcm, dtype=np.int16)
            
            if porcupine.process(pcm) >= 0:
                winsound.Beep(1000, 200)
                talkBack("Yes?")
                print("Wake word detected. Listening for commands...")
                user_command = speechRec()
                if user_command:
                    perform_command_v2(user_command)
                print("Listening for wake word...")

    except Exception as e:
        print("Error:", e)
        talkBack("There was an error initializing the voice assistant")
    finally:
        if porcupine:
            porcupine.delete()
        if audio_stream:
            audio_stream.close()
        if pa:
            pa.terminate()

if __name__ == "__main__":
    main()