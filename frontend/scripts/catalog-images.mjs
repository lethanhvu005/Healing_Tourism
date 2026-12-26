// Build only from local originals. Vite fingerprints the generated assets.
import { mkdir, readdir, rm } from "node:fs/promises";
import { join } from "node:path";
import sharp from "sharp";

const input = join(import.meta.dirname, "../public/assets");
const output = join(import.meta.dirname, "../src/features/catalog/generated");
await rm(output, { recursive: true, force: true });
await mkdir(output, { recursive: true });

for (const file of await readdir(input)) {
  if (!/^(dest-[\w-]+|alpine-bg|alpine-inner|hero-bg|tea-hills-bg)\.jpg$/.test(file)) continue;
  const name = file.slice(0, -4);
  const source = sharp(join(input, file));
  for (const width of [400, 640, 960]) {
    await source.clone().resize({ width, withoutEnlargement: true }).webp({ quality: 80 })
      .toFile(join(output, `${name}-${width}.webp`));
  }
  // Crop the panorama before encoding to avoid sending pixels outside the banner.
  if (name === "hero-bg" || name === "alpine-inner") {
    const { width, height } = await source.metadata();
    for (const size of [800, 1600, 2400]) {
      const strip = Math.round(width / (size === 800 ? 2 : 4));
      const top = Math.round((height - strip) * (name === "hero-bg" ? 0.45 : 0.32));
      await source.clone().extract({ left: 0, top, width, height: strip }).resize(size)
        .webp({ quality: 80 }).toFile(join(output, `panorama-${name}-${size}.webp`));
    }
  }
}
