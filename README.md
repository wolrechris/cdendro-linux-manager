# CDendro & CooRecorder for Linux

CDendro Linux Manager (CLM) is a tool for setting up the [Wine](https://www.winehq.org/) environment necessary for running the Windows versions of CDendro and CooRecorder on Linux. It is a **community project** that is in no way affiliated with the creators of CDendro and CooRecorder, Cybis Elektronik & Data AB.

CLM will set up desktop entries, so after installing you can simply open CDendro and CooRecorder through your Application menu.

## Prerequisites

- Currently CLM only supports Arch Linux. Support for other distributions will be added soon.
- Python 3
- bash

## Usage

1. Download the latest stable version from the [releases section](https://github.com/wolrechris/cdendro-linux-manager/releases)
2. Extract the zip archive
3. Make the file `cdendro-manager` executable. This can either be done by right-clicking the file, going to 'Preferences' and then setting the 'Allow to be executed as program' option in the Permissions section or in the terminal by running `chmod +x cdendro-manager`.
4. Get the installer file. This can either be the installer that was sent to you via Email after buying the program or the [Trial installer](https://www.cybis.se/forfun/dendro/buy/CDendro_CooRecorder_94_TRIAL_Install.exe) publicly available on the Cybis website. Save the downloaded file in the same directory.
5. Execute the installer. This can be done by opening a terminal, navigating to the directory, and then running the command `./cdendro-manager <Installer File>`. To enter the name of the installer file, type the first few letters of the file name, then press TAB to auto-complete the name.

The installer will now start and guide you through the installation. Questions can be answered by typing "y" or "n" and then hitting enter. Should you need to restart the installation you can usually skip the re-creation of the wine prefix, although recreating the prefix may help with solving installation problems.

Once the installation is complete you should find CDendro and CooRecorder entries in your applications menu.

## Uninstall

To update CDendro Linux Manager, first uninstall and then redo the installation steps

```bash
rm -rf ~/.local/share/cdendro-manager/ # Remove manager & program data
rm -rf ~/.local/share/applications/wine/Programs/Cybis # Remove .desktop files
```

## Planned features

- Support for Ubuntu, Debian, Fedora, OpenSuse and deivatives
- GUI
- Uninstaller
