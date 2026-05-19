"use client";
import dynamic from "next/dynamic";
import type { OnMount } from "@monaco-editor/react";

const Editor = dynamic(() => import("@monaco-editor/react").then((m) => m.default), {
  ssr: false,
  loading: () => (
    <div className="text-text-muted flex h-[60vh] items-center justify-center text-sm">
      Loading editor…
    </div>
  ),
});

interface MonacoEditorProps {
  value: string;
  onChange: (v: string) => void;
  height?: string | number;
}

export function MonacoEditor({ value, onChange, height = "60vh" }: MonacoEditorProps) {
  const handleMount: OnMount = (editor) => {
    editor.updateOptions({
      fontSize: 13,
      fontFamily: "var(--font-mono)",
      minimap: { enabled: false },
      scrollBeyondLastLine: false,
      tabSize: 4,
    });
  };
  return (
    <div className="border-border overflow-hidden rounded-md border">
      <Editor
        height={height}
        defaultLanguage="python"
        theme="vs-light"
        value={value}
        onChange={(v) => onChange(v ?? "")}
        onMount={handleMount}
        options={{ automaticLayout: true }}
      />
    </div>
  );
}
