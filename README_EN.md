# 🎙️ MicMod v2.0 - Real-time Voice Modulator

[Русский](README_RU.md) | **English**

**MicMod** is a professional voice modulator for Windows with support for multiple real-time audio processing effects.

![Version](https://img.shields.io/badge/version-2.0-blue)
![Python](https://img.shields.io/badge/python-3.8+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

## ✨ Features

### 🎛️ 10 Professional Audio Effects:

1. **MicTroll** - Original microphone degradation effect
   - Voice interruption
   - Signal distortion
   - Various noise types (White, Square, Triangle)
   - Bit Crush (bit depth reduction)
   - Bass Boost

2. **Reverberation** - Professional reverb (Schroeder algorithm)
   - Comb filters for early reflections
   - Allpass filters for diffusion
   - Room size adjustment (from room to cathedral)
   - Tail duration control
   - High frequency damping

3. **Telephone** - Telephone conversation effect
   - Frequency limiting 300-3400 Hz
   - Characteristic distortion

4. **Underwater** - Underwater effect
   - Low-pass filtering
   - "Bubbling" modulation

5. **Robot** - Robotic voice
   - Adjustable modulation frequency
   - Adjustable intensity

6. **Pitch Shift** - Pitch changing
   - Range: -12 to +12 semitones
   - For creating "chipmunk" or "demon" effects

7. **Echo** - Echo with delay
   - Adjustable delay time
   - Adjustable decay

8. **Distortion** - Distortion/overdrive
   - For aggressive sound

9. **Chorus** - Chorus effect
   - Creates a "choir" effect from one voice

10. **None** - No effects (clean signal)

### 🎨 Key Features:

- ⚡ **Real-time processing** - minimal latency
- 🎚️ **Fully adjustable effects** - all parameters controlled by sliders
- 🎨 **Modern dark UI** - comfortable and pleasant for the eyes
- 🔊 **Virtual Audio Cable support** - works with any application
- 💾 **Compact size** - ready-to-use .exe file

## 📦 Installation

### Option 1: Using ready-made .exe file (recommended)

1. Download `MicMod.exe` from [Releases](../../releases)
2. Install [Virtual Audio Cable](https://vb-audio.com/Cable/)
3. Run `MicMod.exe`

### Option 2: Running from source code

```bash
# Clone the repository
git clone https://github.com/Komilon/MicMod.git
cd MicMod

# Install dependencies
pip install sounddevice numpy scipy PyQt5

# Run the program (English version)
python MicMod_EN.py

# Or Russian version
python MicMod.py
```

## 🚀 Usage

1. **Install Virtual Audio Cable** (required!)
   - Download from [official website](https://vb-audio.com/Cable/)
   - Install and restart your computer

2. **Run MicMod**
   - Open `MicMod.exe` or run `python MicMod_EN.py`

3. **Select effect**
   - Choose desired effect from dropdown menu
   - Adjust parameters using sliders

4. **Start processing**
   - Click "▶ Start" button

5. **Configure applications**
   - In Discord/Skype/Zoom select "CABLE Output (VB-Audio Virtual Cable)" as microphone source
   - Speak into your real microphone - effect will be applied automatically

## 🎛️ Effect Settings

### Reverberation
- **Effect Strength (Wet)**: 0.0-1.0 - balance between dry and processed signal
- **Tail Duration (Feedback)**: 0.2-0.92 - reverb duration time
- **Room Size**: 0.5-2.0 - from small room to concert hall
- **High Damping**: 0.0-0.95 - simulates high frequency absorption

### MicTroll
- **Break Chance**: probability of sudden audio cutoff
- **Distortion Chance**: probability of applying distortion
- **Distortion Amount**: strength of distortion effect
- **Noise Type**: White/Square/Triangle
- **Noise Amount**: background noise level
- **Bit Crush**: bit depth reduction (1-16 bits)
- **Bass Boost**: low frequency boost

### Pitch Shift
- **Pitch Shift**: -12 to +12 semitones
  - Negative values = lower voice
  - Positive values = higher voice

### Echo
- **Delay**: 0.1-1.0 seconds
- **Decay**: 0.0-1.0 - repetition strength

## 🛠️ Technical Details

### Technologies Used:
- **Python 3.8+**
- **PyQt5** - GUI framework
- **sounddevice** - audio I/O
- **NumPy** - array processing
- **SciPy** - digital signal processing (filters)

### Reverb Architecture:
Classic Schroeder algorithm implementation:
- 4 parallel Comb filters (delays: 29.7, 37.1, 41.1, 43.7 ms)
- 2 series Allpass filters (delays: 5.0, 1.7 ms)
- Optional high frequency damping

### System Requirements:
- Windows 7/8/10/11
- Virtual Audio Cable
- 2 GB RAM (recommended)

## 📝 Building

To create your own .exe file:

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name=MicMod MicMod_EN.py
```

The compiled file will be in `dist/MicMod.exe`

## 🌍 Localization

- **English**: `MicMod_EN.py`
- **Russian**: `MicMod.py`

Both versions have identical functionality with localized interface.

## 🤝 Contributing

All improvements are welcome! Create Pull Requests or Issues.

## 📄 License

MIT License - free to use and modify.

## 👨‍💻 Author

**Maden4ik**
- 💬 Telegram: [@Maden4ikArts](https://t.me/Maden4ikArts)
- 🐙 GitHub: [@Maden4ik](https://github.com/Maden4ik)

## 🌟 Acknowledgments

- Original MicTroll idea
- Schroeder reverb algorithm
- Audio DSP developer community

---

⭐ If you like the project - give it a star!
