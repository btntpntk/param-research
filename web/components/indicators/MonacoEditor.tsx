"use client";
import Editor, { type OnMount } from "@monaco-editor/react";

export function MonacoEditor({
  value,
  onChange,
  height = "60vh",
}: {
  value: string;
  onChange: (v: string) => void;
  height?: string | number;
}) {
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
