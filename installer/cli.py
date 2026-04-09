import subprocess
import shutil
import argparse
import os
import pwd

from pathlib import Path
from typing import Tuple

DEPENDENCIES = {
    "core": {
        "common": ["git", "curl"],
        "arch": ["wine", "winetricks", "wine-mono", "wine-gecko"],
    }
}

ENV_FILE_DEFAULT = Path("/tmp/cdendro-manager-env")

def run_command(cmd: list[str], env: dict={}, run_as=None) -> Tuple[int, str, str]:
    if isinstance(run_as, str):
        if run_as == "root":
            cmd = ["sudo"] + cmd
        else:
            sudo_env = []
            for k, v in env.items():
                sudo_env.append(f"{k}={v}")
            cmd = [
                    "sudo",
                    "-u", run_as,
                    "env"] + sudo_env + cmd
    result = subprocess.run(
        cmd,
        env=env,
        text=True,
        capture_output=True
    )

    return result.returncode, result.stdout, result.stderr

def detect_distro() -> str:
    try:
        with open("/etc/os-release") as f:
            data = f.read().lower()
    except FileNotFoundError:
        raise RuntimeError("Cannot detect OS (missing /etc/os-release)")

    if "arch" in data:
        return "arch"
    elif "fedora" in data:
        return "fedora"
    else:
        raise RuntimeError("Unsupported distribution")

def get_user_info() -> pwd.struct_passwd:
    pwd.getpwnam
    uid = int(os.environ["PKEXEC_UID"])
    if uid != None:
        user_info = pwd.getpwuid(uid)
    else:
        # Fallback: Find directory from SUDO_USER env var
        username = os.environ.get("SUDO_USER")
        user_info = pwd.getpwnam(username) if username != None else None

    if user_info == None:
        raise PermissionError("Cannot identify user home. Was the installer executed using either sudo or pkexec?")
    if user_info.pw_uid == 0:
        raise PermissionError("Identified root directory as install destination. Run the script as an unprivileged user instead by using sudo or pkexec.")

    return user_info

def get_env(file_path: Path = ENV_FILE_DEFAULT) -> dict:
    env = {}
    with open(file_path, 'r') as f:
        for line in f:
            # Remove whitespace and skip empty lines or comments
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # Split only on the first '=' to handle values that contain '='
            if '=' in line:
                key, value = line.split('=', 1)
                
                # Remove quotes if the values are wrapped in them
                value = value.strip('"').strip("'")
                
                env[key] = value
                    
    userinfo = get_user_info()
    HOME = Path(userinfo.pw_dir)
    DATA_DIR = HOME / ".local" / "share" / "cdendro-manager"
    PREFIX = DATA_DIR / "wine" 

    env["WINEPREFIX"] = str(PREFIX)
    env["WINEARCH"] = "win64"
    env["HOME"] = str(HOME)
    env["USER"] = userinfo.pw_name
    env["LOGNAME"] = userinfo.pw_name

    return env


class PackageManager:
    def install(self, packages: list[str]):
        raise NotImplementedError
    
    def get_versions(self, packages: list[str]):
        raise NotImplementedError


class Pacman(PackageManager):
    def install(self, packages: list[str]):
        cmd = ["pacman", "-S", "--noconfirm"] + packages
        returncode, _, _ = run_command(cmd)
        if returncode != 0:
            raise RuntimeError("Non-Zero return code received while trying to install packages: ", packages)

    def get_versions(self, packages: list[str]):
        package_versions = {}
        for p in packages:
            cmd = ["pacman", "-Q", p]
            returncode, stdout, _ = run_command(cmd)
            if returncode == 0:
                pkg_info = stdout.split(" ")
                if len(pkg_info) == 2:
                    package_versions[pkg_info[0]] = pkg_info[1].removesuffix("\n")
                else:
                    raise RuntimeError("Unexpected output received from pacman:", stdout)
            else:
                package_versions[p] = None
        return package_versions


class DNF(PackageManager):
    def install(self, packages: list[str]):
        raise NotImplementedError
        # cmd = ["sudo", "dnf", "install", "-y"] + packages
        # run_command(cmd)

    def get_versions(self, packages: list[str]):
        raise NotImplementedError


def get_package_manager() -> PackageManager:
    distro = detect_distro()

    if distro == "arch":
        return Pacman()
    elif distro == "fedora":
        return DNF()
    else:
        raise RuntimeError(f"No package manager for {distro}")


def install_dependencies():
    distro = detect_distro()

    manager = get_package_manager()

    print(f"  Installing core dependencies. This may take a while...")
    for dep in DEPENDENCIES["core"][distro]:
        print(f"  {dep}", end="", flush=True)
        manager.install([dep])
        print(f"\r  {dep} ...done")


def setup_wine():
    print("Setting up wine environment")
    env = get_env()
    USER = env["USER"]

    # Execute wine config
    print("  winecfg", end="", flush=True)
    cmd_exit, _, cmd_err = run_command(["winecfg", "-q"], env=env, run_as=USER)
    if cmd_exit == 0:
        print(f"\r  winecfg ...done")
    else:
        print(f"\r  winecfg ...error")
        print(cmd_err)

    # Set OS to Windows 10
    print("  use win10", end="", flush=True)
    cmd_exit, _, cmd_err = run_command(["winetricks", "-q", "win10"], env=env, run_as=USER)
    if cmd_exit == 0:
        print(f"\r  use win10 ...done")
    else:
        print(f"\r  use win10 ...error")
        print(cmd_err)

    # Remove wine mono
    print("  remove wine mono", end="", flush=True)
    cmd_exit, _, cmd_err = run_command(["winetricks", "-q", "remove_mono"], env=env, run_as=USER)
    if cmd_exit == 0:
        print(f"\r  remove wine mono ...done")
    else:
        print(f"\r  remove wine mono ...error")
        print(cmd_err)

    # Basic winetricks things
    print("  fontsmooth=rgb, gdiplus, msxm16", end="", flush=True)
    cmd_exit, _, cmd_err = run_command([
        "winetricks", "-q",
        "fontsmooth=rgb",
        "gdiplus",
        "msxml6"
    ], env=env, run_as=USER)
    if cmd_exit == 0:
        print(f"\r  fontsmooth=rgb, gdiplus, msxm16 ...done")
    else:
        print(f"\r  fontsmooth=rgb, gdiplus, msxm16 ...error")
        print(cmd_err)

    # Install .NET
    print("  dotnet48", end="", flush=True)
    cmd_exit, _, cmd_err = run_command(["winetricks", "-q", "dotnet48"], env=env, run_as=USER)
    if cmd_exit == 0:
        print(f"\r  dotnet48 ...done")
    else:
        print(f"\r  dotnet48 ...error")
        print(cmd_err)

    print("Wine environment setup complete.")

def install_cdendro(installer_file: str):
    env = get_env()

    print("Running CDendro Installer...")
    cmd_exit, _, cmd_err = run_command(["wine", installer_file], env=env, run_as=env["USER"])
    if cmd_exit == 0:
        print("...Installation successful")
    else:
        print("...Installation failed")
        print(cmd_err)


def create_desktop_entry(name: str, exec_path: Path, prefix: Path, home: Path):
    applications_dir = home / ".local" / "share" / "applications"
    applications_dir.mkdir(parents=True, exist_ok=True)

    desktop_file = applications_dir / f"{name.lower()}.desktop"

    content = f"""[Desktop Entry]
Name={name}
Comment=Run {name} via Wine
Exec=env WINEPREFIX={prefix} wine "{exec_path}"
Type=Application
StartupNotify=true
Icon=wine
Categories=Utility;
"""

    desktop_file.write_text(content)

    # make executable
    desktop_file.chmod(0o755)

    return desktop_file

def create_desktop_files():
    userinfo = get_user_info()
    HOME = Path(userinfo.pw_dir)
    DATA_DIR = HOME / ".local" / "share" / "cdendro-manager"
    PREFIX = DATA_DIR / "wine" 

    cybis_path = PREFIX / "drive_c" / "Program Files (x86)" / "Cybis"
    cdendro_path = None
    coorecorder_path = None

    for p in cybis_path.glob("*"):
        if p.is_dir():
            if p.name.startswith("CDendro"):
                cdendro_path = cybis_path / p
            elif p.name.startswith("CooRecorder"):
                coorecorder_path = cybis_path / p

    if cdendro_path == None:
        raise RuntimeError("Could not find CDendro directory!")
    if coorecorder_path == None:
        raise RuntimeError("Could not find CooRecorder directory!")

    cdendro_executable = None
    for p in cdendro_path.glob("*.exe"):
        if p.name.startswith("CDendro"):
            cdendro_executable = cdendro_path / p
            cdendro_name = str(p).removesuffix(".exe")
    if cdendro_executable == None:
        raise RuntimeError("Could not find CDendro executable!")

    coorecorder_executable = None
    for p in coorecorder_path.glob("*.exe"):
        if p.name.startswith("CooRecorder"):
            coorecorder_executable = coorecorder_path / p
            coorecorder_name = str(p).removesuffix(".exe")
    if coorecorder_executable == None:
        raise RuntimeError("Could not find CooRecorder executable!")

    #Create .desktop entries
    cdendro_desktop = create_desktop_entry(
        cdendro_name, cdendro_executable, PREFIX, HOME
    )

    coorecorder_desktop = create_desktop_entry(
        coorecorder_name, coorecorder_executable, PREFIX, HOME
    )

    return cdendro_desktop, coorecorder_desktop



def main():
    env = get_env()
    
    # Dependency setup
    print("Setting up dependencies")
    print(f"  Detected supported distribution: {detect_distro()}")
    manager = get_package_manager()
    versions = manager.get_versions(DEPENDENCIES["core"][detect_distro()])
    print(f"  Found installed dependency versions: {versions.items()}")
    if None in versions.values():
        print("  Installing missing dependencies")
        install_dependencies()


    # Wine setup
    if os.path.exists(env["WINEPREFIX"]):
        print(f"A wine prefix (=virtual Windows filesystem) already exists at {env['WINEPREFIX']}.")
        choice = input("Do you want to recreate this prefix? [Y/n] ")
        if choice.lower() == "n":
            print("Keeping existing wine prefix.")
        else:
            #safety check before recursively removing dir
            print("Deleting existing wine prefix.")
            illegal_paths = [env["HOME"], "", "/", None]
            for p in illegal_paths:
                if env["WINEPREFIX"] == p:
                    raise RuntimeError("Illegal path found for WINEPREFIX:", env["WINEPREFIX"])

            shutil.rmtree(env["WINEPREFIX"])
            setup_wine()
    else:
        setup_wine()

    # CDendro installer
    parser = argparse.ArgumentParser(description="CDendro Manager installer script")
    parser.add_argument("installer_file", help="Path to the .exe installer file")
    args = parser.parse_args()

    print("")
    print("The program installer will now be executed. Please consider the following:")
    print("  1. It is highly recommended to leave all installer options at their default values.")
    print("  2. Sometimes the 'background window' will open in front of the installer. If this happens, switch to the correct window by pressing Alt+Tab or selecting the installer window in the task bar.")
    print("  3. Close the installer and/or CDendro after the installation is completed. Only then will the program show up in your applications menu/start menu")
    input("Press enter to continue the installation...")
    install_cdendro(args.installer_file)

    # Create desktop files
    # print("Creating application menu entries")
    # cdendro_desktop, coorecorder_desktop = create_desktop_files()
    # print(f"  {cdendro_desktop}")
    # print(f"  {coorecorder_desktop}")


    print("Installer script finished. Exiting...")
    exit(0)


if __name__ == "__main__":
    main()
