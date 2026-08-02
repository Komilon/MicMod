# Import necessary modules
import sys
import sounddevice as sd
import numpy as np
import random
from scipy import signal
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                             QSlider, QLabel, QPushButton, QComboBox,
                             QMessageBox, QScrollArea)
from PyQt5.QtCore import Qt, QThread, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices

# Audio constants
CHUNK = 1024
CHANNELS = 1
RATE = 44100


class _CombFilter:
    """Comb filter for reverberation"""
    def __init__(self, delay_samples, feedback):
        self.buf = np.zeros(max(1, delay_samples), dtype=np.float32)
        self.pos = 0
        self.feedback = feedback

    def process(self, col):
        out = np.empty_like(col)
        for i in range(len(col)):
            delayed = self.buf[self.pos]
            out[i] = delayed
            self.buf[self.pos] = col[i] + delayed * self.feedback
            self.pos = (self.pos + 1) % len(self.buf)
        return out


class _AllpassFilter:
    """Allpass filter for reverberation"""
    def __init__(self, delay_samples, gain=0.5):
        self.buf = np.zeros(max(1, delay_samples), dtype=np.float32)
        self.pos = 0
        self.gain = gain

    def process(self, col):
        out = np.empty_like(col)
        for i in range(len(col)):
            buffered = self.buf[self.pos]
            value = -self.gain * col[i] + buffered
            self.buf[self.pos] = col[i] + self.gain * value
            self.pos = (self.pos + 1) % len(self.buf)
            out[i] = value
        return out


class AudioEffects:
    """Class with all audio effects"""

    @staticmethod
    def apply_telephone(audio_data, lowcut=300, highcut=3400):
        """Telephone effect - frequency limiting"""
        nyquist = RATE / 2
        low = lowcut / nyquist
        high = highcut / nyquist

        try:
            b, a = signal.butter(4, [low, high], btype='band')
            filtered = signal.lfilter(b, a, audio_data)
            # Add slight distortion
            filtered = np.clip(filtered * 1.5, -1, 1)
            return filtered
        except:
            return audio_data

    @staticmethod
    def apply_underwater(audio_data, depth=0.5):
        """Underwater effect"""
        # Low-pass filter
        cutoff = 1000 - (depth * 500)
        nyquist = RATE / 2
        normal_cutoff = cutoff / nyquist

        try:
            b, a = signal.butter(4, normal_cutoff, btype='low')
            filtered = signal.lfilter(b, a, audio_data)
            # Add "bubbling" effect
            wobble = np.sin(np.arange(len(audio_data)) * 0.05) * depth * 0.3
            filtered = filtered * (1 + wobble)
            return np.clip(filtered, -1, 1)
        except:
            return audio_data

    @staticmethod
    def apply_robot(audio_data, frequency=10, intensity=0.5):
        """Robotic voice"""
        modulator = np.sin(2 * np.pi * frequency * np.arange(len(audio_data)) / RATE)
        modulated = audio_data * (1 + modulator * intensity)
        return np.clip(modulated, -1, 1)

    @staticmethod
    def apply_distortion(audio_data, amount=0.5):
        """Distortion"""
        return np.clip(audio_data * (1 + amount * 5), -1, 1)

    @staticmethod
    def apply_chorus(audio_data, rate=1.5, depth=0.3):
        """Chorus effect"""
        modulation = np.sin(2 * np.pi * rate * np.arange(len(audio_data)) / RATE)
        delay_samples = (modulation * depth * RATE * 0.02).astype(int)

        output = audio_data.copy()
        for i in range(len(audio_data)):
            delay = abs(delay_samples[i])
            if i - delay >= 0:
                output[i] = (audio_data[i] + audio_data[i - delay]) / 2

        return output


class AudioThread(QThread):
    error_signal = pyqtSignal(str)

    def __init__(self, params, parent=None):
        super().__init__(parent)
        self.params = params
        self.running = True
        self.stream = None
        # Buffer for echo
        self.echo_buffer = np.zeros(int(RATE * 1.0))
        # Initialize reverb
        self.init_reverb()

    def init_reverb(self):
        """Initialize Comb and Allpass filters for reverb (Schroeder algorithm)"""
        # Delay parameters in milliseconds
        comb_ms = [29.7, 37.1, 41.1, 43.7]
        allpass_ms = [5.0, 1.7]

        room_size = self.params.get('reverb_room_size', 1.0)
        feedback = self.params.get('reverb_feedback', 0.78)

        # Create filters
        self.reverb_combs = [
            _CombFilter(int(RATE * ms * room_size / 1000), feedback)
            for ms in comb_ms
        ]
        self.reverb_allpasses = [
            _AllpassFilter(int(RATE * ms * room_size / 1000))
            for ms in allpass_ms
        ]
        self.reverb_prev_sample = 0.0

    def run(self):
        try:
            # Find Virtual Cable
            virtual_cable_index = self.find_virtual_cable()
            if virtual_cable_index is None:
                self.error_signal.emit("Virtual Audio Cable not found!")
                return

            # Start stream
            self.stream = sd.Stream(
                samplerate=RATE,
                blocksize=CHUNK,
                channels=CHANNELS,
                dtype='float32',
                callback=self.audio_callback,
                device=(None, virtual_cable_index)
            )

            self.stream.start()

            while self.running:
                sd.sleep(100)

            if self.stream:
                self.stream.stop()
                self.stream.close()

        except Exception as e:
            self.error_signal.emit(f"Audio stream error: {str(e)}")

    def find_virtual_cable(self):
        """Find Virtual Audio Cable index"""
        devices = sd.query_devices()
        for i, device in enumerate(devices):
            if "CABLE Input" in device['name']:
                return i
        return None

    def audio_callback(self, indata, outdata, frames, time, status):
        """Callback function for audio processing"""
        if status:
            print(f'Status: {status}')

        audio_data = indata[:, 0].copy()
        processed = self.process_audio(audio_data)
        outdata[:, 0] = processed

    def process_audio(self, audio_data):
        """Audio processing with effects"""
        effect_type = self.params.get('effect_type', 'None')

        # Apply selected effect
        if effect_type == 'MicTroll':
            audio_data = self.apply_mictroll(audio_data)
        elif effect_type == 'Reverberation':
            audio_data = self.apply_reverb_realtime(audio_data)
        elif effect_type == 'Telephone':
            audio_data = AudioEffects.apply_telephone(
                audio_data,
                self.params.get('tel_lowcut', 300),
                self.params.get('tel_highcut', 3400)
            )
        elif effect_type == 'Underwater':
            audio_data = AudioEffects.apply_underwater(
                audio_data,
                self.params.get('underwater_depth', 0.5)
            )
        elif effect_type == 'Robot':
            audio_data = AudioEffects.apply_robot(
                audio_data,
                self.params.get('robot_frequency', 10),
                self.params.get('robot_intensity', 0.5)
            )
        elif effect_type == 'Pitch Shift':
            audio_data = self.apply_pitch_shift_realtime(audio_data)
        elif effect_type == 'Echo':
            audio_data = self.apply_echo_realtime(audio_data)
        elif effect_type == 'Distortion':
            audio_data = AudioEffects.apply_distortion(
                audio_data,
                self.params.get('distortion_amount', 0.5)
            )
        elif effect_type == 'Chorus':
            audio_data = AudioEffects.apply_chorus(
                audio_data,
                self.params.get('chorus_rate', 1.5),
                self.params.get('chorus_depth', 0.3)
            )

        return np.clip(audio_data, -1, 1)

    def apply_reverb_realtime(self, audio_data):
        """Real-time reverb (Schroeder algorithm with Comb and Allpass filters)"""
        wet = self.params.get('reverb_wet', 0.35)
        damping = self.params.get('reverb_damping', 0.0)

        # Check if room_size or feedback changed
        current_room = self.params.get('reverb_room_size', 1.0)
        current_feedback = self.params.get('reverb_feedback', 0.78)

        # Recreate filters if parameters changed
        if (not hasattr(self, 'reverb_room_cache') or
            self.reverb_room_cache != current_room or
            self.reverb_feedback_cache != current_feedback):
            self.reverb_room_cache = current_room
            self.reverb_feedback_cache = current_feedback
            self.init_reverb()

        # Apply Comb filters (parallel)
        wet_signal = np.zeros_like(audio_data)
        for comb in self.reverb_combs:
            wet_signal += comb.process(audio_data)
        wet_signal /= len(self.reverb_combs)

        # Apply Allpass filters (series)
        for allpass in self.reverb_allpasses:
            wet_signal = allpass.process(wet_signal)

        # Apply damping (high frequency attenuation)
        if damping > 0:
            for i in range(len(wet_signal)):
                self.reverb_prev_sample = wet_signal[i] * (1.0 - damping) + self.reverb_prev_sample * damping
                wet_signal[i] = self.reverb_prev_sample

        # Mix dry and wet signals
        output = audio_data * (1.0 - wet) + wet_signal * wet
        return np.clip(output, -1, 1)

    def apply_echo_realtime(self, audio_data):
        """Real-time echo with buffering"""
        delay_time = self.params.get('echo_delay', 0.3)
        decay = self.params.get('echo_decay', 0.5)

        output = audio_data.copy()
        delay_samples = int(RATE * delay_time)

        if delay_samples > 0 and delay_samples < len(self.echo_buffer):
            # Shift buffer
            self.echo_buffer = np.roll(self.echo_buffer, len(audio_data))
            self.echo_buffer[:len(audio_data)] = audio_data

            # Add echo
            if delay_samples < len(self.echo_buffer):
                output += self.echo_buffer[delay_samples:delay_samples+len(audio_data)] * decay

        return np.clip(output, -1, 1)

    def apply_pitch_shift_realtime(self, audio_data):
        """Real-time pitch shift (simplified version)"""
        semitones = self.params.get('pitch_semitones', 0)

        if semitones == 0:
            return audio_data

        # Simple pitch shift via resampling
        shift_factor = 2 ** (semitones / 12.0)

        # Change playback speed
        indices = np.round(np.arange(0, len(audio_data), shift_factor)).astype(int)
        indices = indices[indices < len(audio_data)]

        if len(indices) == 0:
            return audio_data

        shifted = audio_data[indices]

        # Interpolate back to original size
        if len(shifted) != len(audio_data):
            x_old = np.linspace(0, 1, len(shifted))
            x_new = np.linspace(0, 1, len(audio_data))
            shifted = np.interp(x_new, x_old, shifted)

        return shifted

    def apply_mictroll(self, audio_data):
        """Original MicTroll effect"""
        if random.random() < self.params.get('break_chance', 0):
            audio_data.fill(0)
        elif random.random() < self.params.get('distort_chance', 0):
            audio_data = np.clip(audio_data * (1 + self.params.get('distort_amount', 0)), -1, 1)

        # Noise
        noise = self.generate_noise(self.params.get('noise_type', 'None'), len(audio_data))
        audio_data += noise * self.params.get('noise_amount', 0)

        # Bit crush
        bits = self.params.get('bit_crush', 16)
        if bits < 16:
            steps = 2 ** bits
            audio_data = np.round(audio_data * steps) / steps

        # Bass boost
        boost = self.params.get('bass_boost', 0)
        if boost > 0:
            audio_data = np.clip(audio_data * (1 + boost * 10), -1, 1)

        return audio_data

    def generate_noise(self, noise_type, length):
        if noise_type == 'White':
            return np.random.uniform(-1, 1, length)
        elif noise_type == 'Square':
            return np.sign(np.sin(np.linspace(0, 2 * np.pi, length)))
        elif noise_type == 'Triangle':
            return 2 * np.abs(2 * (np.linspace(0, 1, length) - np.floor(0.5 + np.linspace(0, 1, length)))) - 1
        return np.zeros(length)

    def stop(self):
        self.running = False


class ControlPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.params = self.default_params()
        self.audio_thread = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle('MicMod v2.0 - By Maden4ik')
        self.setStyleSheet(self.load_style_sheet())
        self.resize(600, 500)

        main_layout = QVBoxLayout()

        # Header
        header_layout = QHBoxLayout()
        title = QLabel('🎙️ MicMod v2.0 - Voice Modulator')
        title.setStyleSheet('font-size: 14pt; font-weight: bold; color: #7A6ABA;')
        header_layout.addWidget(title, alignment=Qt.AlignLeft)
        header_layout.addStretch()

        github_btn = QPushButton('Github')
        github_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://github.com/Maden4ik")))
        telegram_btn = QPushButton('Telegram')
        telegram_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://t.me/Maden4ikArts")))

        header_layout.addWidget(telegram_btn)
        header_layout.addWidget(github_btn)
        main_layout.addLayout(header_layout)

        # Effect selection
        effect_layout = QHBoxLayout()
        effect_label = QLabel('Select Effect:')
        effect_label.setStyleSheet('font-weight: bold;')
        effect_layout.addWidget(effect_label)
        self.effect_combo = QComboBox()
        self.effect_combo.addItems([
            'None', 'MicTroll', 'Reverberation', 'Telephone',
            'Underwater', 'Robot', 'Pitch Shift', 'Echo',
            'Distortion', 'Chorus'
        ])
        self.effect_combo.currentTextChanged.connect(self.on_effect_changed)
        effect_layout.addWidget(self.effect_combo)
        main_layout.addLayout(effect_layout)

        # Effect settings area
        self.effect_settings_area = QScrollArea()
        self.effect_settings_area.setWidgetResizable(True)
        self.effect_settings_widget = QWidget()
        self.effect_settings_layout = QVBoxLayout(self.effect_settings_widget)
        self.effect_settings_area.setWidget(self.effect_settings_widget)
        main_layout.addWidget(self.effect_settings_area)

        # Control buttons
        control_layout = QHBoxLayout()
        self.start_btn = QPushButton('▶ Start')
        self.start_btn.setStyleSheet('background-color: #2E7D32; padding: 12px;')
        self.stop_btn = QPushButton('⏹ Stop')
        self.stop_btn.setStyleSheet('background-color: #C62828; padding: 12px;')
        self.start_btn.clicked.connect(self.start_audio)
        self.stop_btn.clicked.connect(self.stop_audio)
        self.stop_btn.setEnabled(False)

        control_layout.addStretch()
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.stop_btn)
        control_layout.addStretch()

        main_layout.addLayout(control_layout)
        self.setLayout(main_layout)

        # Show settings for default effect
        self.on_effect_changed('None')
        self.show()

    def default_params(self):
        return {
            'effect_type': 'None',
            # MicTroll
            'break_chance': 0.1,
            'distort_chance': 0.2,
            'distort_amount': 0.5,
            'noise_type': 'None',
            'noise_amount': 0.1,
            'bit_crush': 16,
            'bass_boost': 0,
            # Reverberation
            'reverb_wet': 0.35,
            'reverb_feedback': 0.78,
            'reverb_room_size': 1.0,
            'reverb_damping': 0.0,
            # Telephone
            'tel_lowcut': 300,
            'tel_highcut': 3400,
            # Underwater
            'underwater_depth': 0.5,
            # Robot
            'robot_frequency': 10,
            'robot_intensity': 0.5,
            # Pitch Shift
            'pitch_semitones': 0,
            # Echo
            'echo_delay': 0.3,
            'echo_decay': 0.5,
            # Distortion
            'distortion_amount': 0.5,
            # Chorus
            'chorus_rate': 1.5,
            'chorus_depth': 0.3
        }

    def load_style_sheet(self):
        return """
        QWidget {
            background-color: #1E1E2E;
            color: #D0D0E0;
            font-family: 'Segoe UI', Arial, sans-serif;
        }
        QPushButton {
            background-color: #4A4A6A;
            color: #E0E0F0;
            border: none;
            border-radius: 4px;
            padding: 8px 15px;
            font-weight: 500;
        }
        QPushButton:hover {
            background-color: #5A5A7A;
        }
        QPushButton:pressed {
            background-color: #3A3A5A;
        }
        QPushButton:disabled {
            background-color: #2A2A3A;
            color: #606060;
        }
        QSlider::groove:horizontal {
            background: #3A3A4A;
            height: 6px;
            border-radius: 3px;
        }
        QSlider::handle:horizontal {
            background: #7A6ABA;
            border: none;
            width: 14px;
            height: 14px;
            margin: -4px 0;
            border-radius: 7px;
        }
        QComboBox {
            background-color: #2A2A3A;
            color: #D0D0E0;
            border: 1px solid #3A3A4A;
            border-radius: 4px;
            padding: 6px;
        }
        QComboBox::drop-down {
            border: none;
        }
        QComboBox::down-arrow {
            image: none;
            border-left: 4px solid transparent;
            border-right: 4px solid transparent;
            border-top: 6px solid #D0D0E0;
        }
        QLabel {
            color: #A0A0C0;
        }
        QScrollArea {
            border: none;
        }
        """

    def create_slider(self, name, min_val, max_val, default, param_key, scale=1.0):
        """Creates slider with label and value"""
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 5)

        label_layout = QHBoxLayout()
        label = QLabel(name)
        value_label = QLabel(f'{default * scale:.2f}')
        label_layout.addWidget(label)
        label_layout.addStretch()
        label_layout.addWidget(value_label)

        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(int(min_val / scale))
        slider.setMaximum(int(max_val / scale))
        slider.setValue(int(default / scale))

        def update_value(val):
            actual_value = val * scale
            value_label.setText(f'{actual_value:.2f}')
            self.params[param_key] = actual_value
            if self.audio_thread:
                self.audio_thread.params = self.params

        slider.valueChanged.connect(update_value)

        layout.addLayout(label_layout)
        layout.addWidget(slider)

        return container

    def on_effect_changed(self, effect_name):
        """Change settings when effect changes"""
        # Clear current settings
        while self.effect_settings_layout.count():
            item = self.effect_settings_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.params['effect_type'] = effect_name

        # Add settings depending on effect
        if effect_name == 'MicTroll':
            self.effect_settings_layout.addWidget(self.create_slider(
                'Break Chance', 0, 1, 0.1, 'break_chance', 0.01
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'Distortion Chance', 0, 1, 0.2, 'distort_chance', 0.01
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'Distortion Amount', 0, 1, 0.5, 'distort_amount', 0.01
            ))

            noise_widget = QWidget()
            noise_layout = QHBoxLayout(noise_widget)
            noise_layout.addWidget(QLabel('Noise Type:'))
            noise_combo = QComboBox()
            noise_combo.addItems(['None', 'White', 'Square', 'Triangle'])
            noise_combo.currentTextChanged.connect(lambda t: self.params.update({'noise_type': t}))
            noise_layout.addWidget(noise_combo)
            self.effect_settings_layout.addWidget(noise_widget)

            self.effect_settings_layout.addWidget(self.create_slider(
                'Noise Amount', 0, 1, 0.1, 'noise_amount', 0.01
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'Bit Crush (bits)', 1, 16, 16, 'bit_crush', 1.0
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'Bass Boost', 0, 1, 0, 'bass_boost', 0.01
            ))

        elif effect_name == 'Reverberation':
            self.effect_settings_layout.addWidget(self.create_slider(
                'Effect Strength (Wet)', 0, 1, 0.35, 'reverb_wet', 0.01
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'Tail Duration (Feedback)', 0.2, 0.92, 0.78, 'reverb_feedback', 0.01
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'Room Size', 0.5, 2.0, 1.0, 'reverb_room_size', 0.05
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'High Damping', 0, 0.95, 0.0, 'reverb_damping', 0.01
            ))

        elif effect_name == 'Telephone':
            self.effect_settings_layout.addWidget(self.create_slider(
                'Low Frequency (Hz)', 200, 500, 300, 'tel_lowcut', 1.0
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'High Frequency (Hz)', 3000, 4000, 3400, 'tel_highcut', 1.0
            ))

        elif effect_name == 'Underwater':
            self.effect_settings_layout.addWidget(self.create_slider(
                'Depth', 0, 1, 0.5, 'underwater_depth', 0.01
            ))

        elif effect_name == 'Robot':
            self.effect_settings_layout.addWidget(self.create_slider(
                'Modulation Frequency (Hz)', 1, 20, 10, 'robot_frequency', 1.0
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'Intensity', 0, 1, 0.5, 'robot_intensity', 0.01
            ))

        elif effect_name == 'Pitch Shift':
            self.effect_settings_layout.addWidget(self.create_slider(
                'Pitch Shift (semitones)', -12, 12, 0, 'pitch_semitones', 1.0
            ))

        elif effect_name == 'Echo':
            self.effect_settings_layout.addWidget(self.create_slider(
                'Delay (sec)', 0.1, 1, 0.3, 'echo_delay', 0.01
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'Decay', 0, 1, 0.5, 'echo_decay', 0.01
            ))

        elif effect_name == 'Distortion':
            self.effect_settings_layout.addWidget(self.create_slider(
                'Distortion Level', 0, 1, 0.5, 'distortion_amount', 0.01
            ))

        elif effect_name == 'Chorus':
            self.effect_settings_layout.addWidget(self.create_slider(
                'Speed (Hz)', 0.5, 5, 1.5, 'chorus_rate', 0.1
            ))
            self.effect_settings_layout.addWidget(self.create_slider(
                'Depth', 0, 1, 0.3, 'chorus_depth', 0.01
            ))

        else:  # None
            info = QLabel('No effect selected.\nAudio passes through unchanged.')
            info.setAlignment(Qt.AlignCenter)
            info.setStyleSheet('color: #7A6ABA; padding: 20px; font-size: 12pt;')
            self.effect_settings_layout.addWidget(info)

        self.effect_settings_layout.addStretch()

    def start_audio(self):
        if not self.audio_thread:
            self.audio_thread = AudioThread(self.params, self)
            self.audio_thread.error_signal.connect(self.show_error)
            self.audio_thread.start()
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)

    def stop_audio(self):
        if self.audio_thread:
            self.audio_thread.stop()
            self.audio_thread.wait()
            self.audio_thread = None
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)

    def show_error(self, message):
        QMessageBox.critical(self, "Error", message)
        self.stop_audio()

    def closeEvent(self, event):
        self.stop_audio()
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = ControlPanel()
    sys.exit(app.exec_())
