import unittest
from mcmm.utils.version_processors import (
    process_forge_client, process_forge_loader,
    process_fabric_client, process_fabric_loader,
    process_neoforge_client, process_neoforge_loader,
    process_quilt_client, process_quilt_loader,
    process_vanilla_client, process_vanilla_loader,
)


class ForgeTests(unittest.TestCase):
    def test_client(self):
        self.assertEqual(process_forge_client("1.20.1-47.2.0"), "1.20.1")
        self.assertEqual(process_forge_client("1.12.2-14.23.5.2859"), "1.12.2")

    def test_loader_old(self):
        # < 1.13 — версия после первого дефиса
        self.assertEqual(process_forge_loader("1.12.2-14.23.5.2859"),
                         "Forge 14.23.5.2859")

    def test_loader_new(self):
        # >= 1.13 — последний сегмент
        self.assertEqual(process_forge_loader("1.20.1-47.2.0"),
                         "Forge 47.2.0")


class FabricTests(unittest.TestCase):
    def test_client_with_loader(self):
        self.assertEqual(process_fabric_client("fabric-loader-0.15.0-1.20.1"),
                         "1.20.1")

    def test_client_without_loader(self):
        self.assertEqual(process_fabric_client("1.20.1"), "1.20.1")

    def test_loader_with_loader(self):
        self.assertEqual(process_fabric_loader("fabric-loader-0.15.0-1.20.1"),
                         "Fabric 0.15.0")

    def test_loader_without_loader(self):
        self.assertEqual(process_fabric_loader("1.20.1"), "Fabric 1.20.1")


class NeoForgeTests(unittest.TestCase):
    def test_client_neoforge_prefix(self):
        self.assertIsNone(process_neoforge_client("neoforge-21.1.65"))

    def test_client_plain(self):
        self.assertEqual(process_neoforge_client("1.21.1"), "1.21.1")

    def test_loader(self):
        self.assertEqual(process_neoforge_loader("neoforge-21.1.65"),
                         "Neoforge 21.1.65")


class QuiltTests(unittest.TestCase):
    def test_client_with_loader(self):
        self.assertEqual(process_quilt_client("quilt-loader-0.26.0-1.20.1"),
                         "1.20.1")

    def test_loader_with_loader(self):
        self.assertEqual(process_quilt_loader("quilt-loader-0.26.0-1.20.1"),
                         "Quilt 0.26.0")


class VanillaTests(unittest.TestCase):
    def test_client(self):
        self.assertEqual(process_vanilla_client("1.21.1"), "1.21.1")

    def test_loader(self):
        self.assertEqual(process_vanilla_loader("1.21.1"),
                         "Vanilla Minecraft 1.21.1")