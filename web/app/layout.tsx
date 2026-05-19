import type { Metadata } from "next";
import { Providers } from "./providers";
import "./globals.css";

export const metadata: Metadata = {
  title: "Quant Research Platform",
  description: "Local SET100 backtesting + optimization",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-surface text-text min-h-screen antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
