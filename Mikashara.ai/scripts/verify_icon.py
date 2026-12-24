"""Check that the packaged executable contains the same icon artwork as assets/icon.ico."""

from pathlib import Path
from struct import unpack_from

import pefile


root = Path(__file__).resolve().parent.parent
ico = (root / "assets/icon.ico").read_bytes()
exe = pefile.PE(str(root / "release/win-unpacked/Mikashara.ai.exe"))

icon_images = []
for index in range(unpack_from("<H", ico, 4)[0]):
    size, offset = unpack_from("<II", ico, 6 + index * 16 + 8)
    icon_images.append(ico[offset:offset + size])

embedded = []
for resource_type in exe.DIRECTORY_ENTRY_RESOURCE.entries:
    if resource_type.id != 3:  # RT_ICON
        continue
    for resource_name in resource_type.directory.entries:
        for language in resource_name.directory.entries:
            data = language.data.struct
            embedded.append(exe.get_data(data.OffsetToData, data.Size))

matches = sum(image in embedded for image in icon_images)
print(f"Matched {matches}/{len(icon_images)} icon sizes in the Windows executable")
if matches != len(icon_images):
    raise SystemExit(1)
