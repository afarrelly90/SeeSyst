"""Small dated reference set, not a live market ranking or a price database.

Facts are reference-design requirements; exact board-partner models can differ.
Only manufacturer sources are used. Update REVIEWED when reviewing these facts.
"""
from datetime import date

REVIEWED = "2026-12-01"
NVIDIA = "https://www.nvidia.com/en-us/geforce/graphics-cards/compare/"
AMD_GPU = "https://www.amd.com/en/products/specifications/graphics.html"
AMD_CPU = "https://www.amd.com/en/partner/articles/ryzen-9000-series-processors.html"
INTEL_CPU = "https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/006/package-support/"

GPUS = [
    {"name": name, "vram_gb": vram, "reference_psu_w": psu, "source": NVIDIA, "kind": "GPU"}
    for name, vram, psu in (("GeForce RTX 5060", 8, 550), ("GeForce RTX 5060 Ti 16GB", 16, 600),
                            ("GeForce RTX 5070", 12, 650), ("GeForce RTX 5070 Ti", 16, 750),
                            ("GeForce RTX 5080", 16, 850), ("GeForce RTX 5090", 32, 1000))
] + [
    {"name": name, "vram_gb": vram, "reference_psu_w": psu, "source": AMD_GPU, "kind": "GPU"}
    for name, vram, psu in (("Radeon RX 9060 XT 16GB", 16, 450), ("Radeon RX 9070", 16, 650),
                            ("Radeon RX 9070 XT", 16, 750))
]
CPUS = [
    {"name": name, "socket": "AM5", "memory": "DDR5", "source": AMD_CPU, "kind": "CPU"}
    for name in ("Ryzen 5 9600X", "Ryzen 7 9700X", "Ryzen 7 9800X3D", "Ryzen 9 9950X3D")
] + [{"name": "Core Ultra 200S desktop platform", "socket": "LGA1851", "memory": "DDR5", "source": INTEL_CPU, "kind": "CPU"}]
PARTS = GPUS + CPUS


def find(name):
    return next((dict(part) for part in PARTS if part["name"].casefold() == name.strip().casefold()), None)


def context(today=None):
    age = ((today or date.today()) - date.fromisoformat(REVIEWED)).days
    return {"reviewed": REVIEWED, "stale": age > 90, "parts": PARTS,
            "scope": "Selected desktop candidates, not an exhaustive or live ranking. No benchmarks, current prices or availability. Verify exact model specifications and motherboard CPU support/BIOS lists before buying."}
