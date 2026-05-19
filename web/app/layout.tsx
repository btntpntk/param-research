import type { Metadata } from "next";
import { Providers } from "./providers";
import "./globals.css";

export const metadata: Metadata = {
  title: "Quant Research Platform",
  description: "Local SET100 backtesting + optimization",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // suppressHydrationWarning here covers `<body>`-level attribute injection by
    // browser extensions (Grammarly, etc.). It is scoped to this element's own
    // attributes — children still get full hydration checks.
    <html lang="en" suppressHydrationWarning>
      <body className="bg-surface text-text min-h-screen antialiased" suppressHydrationWarning>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
