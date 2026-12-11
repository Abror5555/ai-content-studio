/** @type {import('next').NextConfig} */
const nextConfig = {
  // Statik eksport: veb-sayt sifatida ham, Capacitor (APK) ichida ham ishlaydi.
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
};

export default nextConfig;
