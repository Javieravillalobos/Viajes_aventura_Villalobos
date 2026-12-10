import unittest
from domain.package import PackageDestinationItem, TravelPackage


class PackageRulesTests(unittest.TestCase):
    def test_package_requires_at_least_two_destinations(self):
        with self.assertRaisesRegex(ValueError, "al menos dos destinos"):
            TravelPackage(
                name="Escapada",
                destinations=[PackageDestinationItem(destination_id=1, visit_order=1)],
            )

    def test_package_accepts_two_distinct_destinations(self):
        package = TravelPackage(
            name="Ruta Andina",
            destinations=[
                PackageDestinationItem(destination_id=1, visit_order=1),
                PackageDestinationItem(destination_id=2, visit_order=2),
            ],
        )
        self.assertEqual(len(package.destinations), 2)

    def test_package_rejects_duplicate_destination(self):
        with self.assertRaisesRegex(ValueError, "No se puede repetir"):
            TravelPackage(
                name="Ruta duplicada",
                destinations=[
                    PackageDestinationItem(destination_id=1, visit_order=1),
                    PackageDestinationItem(destination_id=1, visit_order=2),
                ],
            )


if __name__ == "__main__":
    unittest.main()
