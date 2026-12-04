# tvrename/config.py
import configparser

def load_config(config_path, shift_override=None):
    """Resolves the episode shift.

    Precedence is ``--shift`` > ``.config`` > the default of 0: a flag on the
    command line is a deliberate one-off, so it wins over a file that may have
    been left behind by an earlier release. A ``.config`` file that exists but
    cannot be used raises ``ValueError`` instead of being ignored, because a
    silently dropped shift renames episodes to the wrong numbers.
    """
    if shift_override is not None:
        if config_path.is_file():
            print(f"Episode shift is set to {shift_override} (--shift, overriding {config_path})")
        else:
            print(f"Episode shift is set to {shift_override} (--shift)")
        return shift_override

    if config_path.is_file():
        print("Configuration file found. Loading values...")
        config = configparser.ConfigParser()
        try:
            # open it ourselves: read(path) hides an unreadable file as an empty
            # config, which would then look like a missing section.
            with open(config_path, encoding="utf-8") as handle:
                config.read_file(handle)
            raw = config["ShiftConfig"].get("episode_shift", 0)
            episode_shift = int(raw)
        except configparser.Error:
            raise ValueError(
                f"{config_path} is not readable as a settings file; it needs a "
                f"[ShiftConfig] section header."
            ) from None
        except KeyError:
            raise ValueError(f"{config_path} has no [ShiftConfig] section.") from None
        except ValueError:
            raise ValueError(
                f"{config_path}: episode_shift must be an integer, got {raw!r}."
            ) from None
        except OSError as e:
            raise ValueError(f"Cannot read {config_path}: {e}") from None
        print(f"Episode shift is set to {episode_shift}")
        return episode_shift

    if config_path.is_dir():
        print(".config is a directory, skipping configuration load.")
    else:
        print("No configuration file found. Proceeding without shift.")
    return 0
