// Resolves the image_key stored on product_flavors to a bundled asset URL.
// import.meta.glob puts every inventory picture into the Vite asset graph
// regardless of jpg/png/webp, while the database decides which filename each
// flavor points at. An unknown key returns null so the caller can render a
// placeholder instead of a broken image.
const files = import.meta.glob(
  "../assets/inventory-pictures/*.{jpg,jpeg,png,webp,avif}",
  {
    eager: true,
    query: "?url",
    import: "default",
  },
);

const byFilename = Object.fromEntries(
  Object.entries(files).map(([path, url]) => [path.split("/").pop(), url]),
);

export function flavorImage(imageKey) {
  if (!imageKey) return null;
  return byFilename[imageKey] ?? null;
}
