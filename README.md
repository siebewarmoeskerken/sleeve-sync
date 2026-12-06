# 🎵 Sleeve Sync ✨

**Sleeve Sync** automatically updates your **Windows 11 desktop wallpaper and lockscreen** in real time with ultra-high-resolution (up to **3000×3000**) album cover art from the currently playing track. 🖼️🎶

Built natively for Windows 11 using Windows System Media Transport Controls (SMTC) and WinRT APIs. ⚡

## 🎧 Supported Streaming Services

Sleeve Sync listens exclusively to supported music apps and ignores regular browser audio (such as YouTube videos or podcasts):

* 🌊 **TIDAL** *(Desktop app)*
* 🟡 **Qobuz** *(Desktop app)*
* 🟢 **Spotify** *(Desktop & Microsoft Store app)*
* 🟣 **Deezer** *(Desktop app)*
* 🔴 **YouTube Music** *(must be installed as a Progressive Web App / PWA via Chrome or Edge)*

## 🚀 Features

* 🖼️ **Ultra-High-Resolution Artwork:** Fetches master album covers up to `3000×3000` pixels (with automatic fallback to `1400×1400`).
* 🔄 **Desktop & Lockscreen Sync:** Updates both your desktop background and Windows 11 lockscreen simultaneously.
* 🪶 **Zero Bloat:** Overwrites a single temporary file in `%TEMP%` (`sleevesync_current_cover.jpg`) so it never fills up your storage, and runs silently in the background with near-zero resource usage (~2 MB RAM and 0% CPU while idle).

## 📋 Prerequisites

* 🪟 **Windows 11**
* 🐍 **Python 3.10+** *(tested on Python 3.12 64-bit)*

## 🛠️ Installation

1. **Install Python 3.12** *(skip if already installed)*:
   * **Via PowerShell (recommended):**
     ```powershell
     winget install Python.Python.3.12
     ```
   * **Or manually:** Download it from [python.org](https://www.python.org/downloads/) and make sure to check **"Add python.exe to PATH"** during setup. *(Restart PowerShell after installing).*

2. **Clone or download this repository** to a permanent local folder (e.g., `C:\Scripts\sleeve-sync`):
   ```bash
   git clone https://github.com/YOUR_USERNAME/sleeve-sync.git
   cd sleeve-sync
   ```

3. **Install the required Python packages:**
   ```bash
   pip install winsdk requests
   ```

## ⚙️ Windows 11 Configuration

For Sleeve Sync to properly display covers on both screens, configure these two Windows settings:

1. **🖼️ Desktop Fit Mode:**
   * Go to **Settings → Personalization → Background**.
   * Set **Choose a fit for your desktop image** to **Fill** (or **Span** if you want the cover stretched across two stacked monitors).

2. **🔒 Lockscreen Mode:**
   * Go to **Settings → Personalization → Lock screen**.
   * Set **Personalize your lock screen** to **Picture** *(Windows Spotlight or Slideshow will block third-party updates)*.

## ⏰ Run Automatically on Startup (Task Scheduler)

To run Sleeve Sync silently in the background (with no console window) every time you log into Windows, set it up using **Windows Task Scheduler**:

1. **🔍 Find the exact path to `pythonw.exe`:**
   Open PowerShell and run:
   ```powershell
   where.exe pythonw
   ```
   Copy the returned path (e.g., `C:\Users\YourName\AppData\Local\Programs\Python\Python312\pythonw.exe`).

2. **📅 Create the task in Task Scheduler:**
   * Press the **Windows Key**, type **Task Scheduler**, and press **Enter**.
   * In the right-hand panel under *Actions*, click **Create Basic Task...**.
   * **Name:** `Sleeve Sync` → Click **Next**.
   * **Trigger:** Select **When I log on** → Click **Next**.
   * **Action:** Select **Start a program** → Click **Next**.

3. **📂 Configure the program paths:**
   * **Program/script:** Paste your full `pythonw.exe` path in quotes:
     ```text
     "C:\Users\YourName\AppData\Local\Programs\Python\Python312\pythonw.exe"
     ```
   * **Add arguments (optional):** Paste the full path to `sleevesync.py` in quotes:
     ```text
     "C:\Scripts\sleeve-sync\sleevesync.py"
     ```
   * **Start in (optional):** Paste the folder path *without* quotes:
     ```text
     C:\Scripts\sleeve-sync
     ```
   * Click **Next**.

4. **🔋 Configure delay and power settings (Important):**
   * Check **Open the Properties dialog for this task when I click Finish** and click **Finish**.
   * **General tab:** Ensure **Run only when user is logged on** is selected (and *Run with highest privileges* is unchecked).
   * **Triggers tab:** Select your trigger → click **Edit...** → check **Delay task for** and set it to **30 seconds** (or **1 minute** if your script is stored on a cloud drive like Google Drive/OneDrive) → click **OK**.
   * **Conditions tab:** Uncheck **Start the task only if the computer is on AC power** so it also starts on battery.
   * **Settings tab:** Uncheck **Stop the task if it runs longer than...** so it runs indefinitely.
   * Click **OK** to save.

5. **▶️ Start it immediately:**
   * Click **Task Scheduler Library** on the left, right-click **Sleeve Sync**, and select **Run**.

## 💡 Tips & Troubleshooting

* **🔴 YouTube Music Users:** Because YouTube Music does not have a standalone desktop app on Windows, open `music.youtube.com` in Microsoft Edge or Google Chrome, click the **Install YouTube Music** icon in the address bar, and run it as an installed app so Windows registers its session properly.
* **🛑 Stopping the background script:** Open **Task Manager** (`Ctrl + Shift + Esc`), go to the **Details** tab (or look for *IDLE / Python* under *Processes*), right-click `pythonw.exe`, and select **End task**.

## 📄 License

This project is open-source and free to use under the MIT License. ✨
