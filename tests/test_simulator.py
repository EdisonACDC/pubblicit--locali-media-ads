"""Test del simulatore locale (dev/run_local.py): Sonos virtuali e porte degli add-on."""
import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]


def load_simulator():
    spec = importlib.util.spec_from_file_location("carellas_simulator", ROOT / "dev/run_local.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SimulatorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sim = load_simulator()

    def test_ports_match_each_addon_config(self):
        for folder, ports, _ in self.sim.ADDONS.values():
            config = (ROOT / folder / "config.yaml").read_text(encoding="utf-8")
            declared = [int(port) for port in re.findall(r"^  (\d+)/tcp: \d+$", config, re.M)]
            self.assertEqual(sorted(declared), sorted(ports), folder)

    def test_virtual_sonos_spot_ends_and_snapshot_restores_music(self):
        ha = self.sim.VirtualHomeAssistant()
        # All'avvio Sala e Bar suonano insieme, come se la musica fosse partita dall'app Sonos.
        sala = next(s for s in ha.states() if s["entity_id"] == "media_player.sonos_sala")
        self.assertEqual(sala["attributes"]["group_members"], ["media_player.sonos_sala", "media_player.sonos_bar"])
        ha.service("sonos", "snapshot", {"entity_id": ["media_player.sonos_sala"], "with_group": True})
        ha.service("media_player", "unjoin", {"entity_id": ["media_player.sonos_sala", "media_player.sonos_bar"]})
        ha.service("media_player", "play_media", {"entity_id": "media_player.sonos_sala",
                                                  "media_content_id": "http://x/media/spot.mp3"})
        self.assertEqual(ha.speakers["media_player.sonos_sala"]["kind"], "spot")
        ha.service("sonos", "restore", {"entity_id": ["media_player.sonos_sala"]})
        restored = ha.speakers["media_player.sonos_sala"]
        self.assertEqual((restored["title"], restored["coordinator"]), ("Dinner Jazz", "media_player.sonos_sala"))
        self.assertEqual(ha.speakers["media_player.sonos_bar"]["coordinator"], "media_player.sonos_sala")

    def test_unreachable_speaker_raises_like_home_assistant(self):
        ha = self.sim.VirtualHomeAssistant()
        ha.panel_action({"action": "toggle_reachable", "entity_id": "media_player.sonos_bagni"})
        state = next(s for s in ha.states() if s["entity_id"] == "media_player.sonos_bagni")
        self.assertEqual(state["state"], "unavailable")
        with self.assertRaises(RuntimeError):
            ha.service("media_player", "volume_set", {"entity_id": "media_player.sonos_bagni", "volume_level": 0.3})


if __name__ == "__main__":
    unittest.main()
