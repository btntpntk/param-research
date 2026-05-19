import Link from "next/link";
import type { Route } from "next";
import { BarChart3, Beaker, FileCode2, Layers, ListTree, Settings } from "lucide-react";

const items = [
  { href: "/", label: "Dashboard", icon: BarChart3 },
  { href: "/strategies", label: "Strategies", icon: ListTree },
  { href: "/indicators", label: "Indicators", icon: FileCode2 },
  { href: "/optimize/new", label: "Optimize", icon: Beaker },
  { href: "/runs", label: "Runs", icon: Layers },
  { href: "/settings", label: "Settings", icon: Settings },
] as const;

export function TopNav() {
  return (
    <header className="border-border bg-surface-2/50 border-b backdrop-blur">
      <nav
        aria-label="Main navigation"
        className="mx-auto flex max-w-7xl items-center gap-1 px-4 py-3"
      >
        <span className="mr-6 font-mono text-sm font-semibold">qrp</span>
        {items.map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={href as Route<string>}
            className="text-text-muted hover:bg-surface-3 hover:text-text inline-flex h-9 items-center gap-2 rounded-md px-3 text-sm transition-colors"
          >
            <Icon className="h-4 w-4" />
            {label}
          </Link>
        ))}
      </nav>
    </header>
  );
}
