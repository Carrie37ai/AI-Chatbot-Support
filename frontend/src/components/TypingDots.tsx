export function TypingDots() {
  return (
    <div className="flex items-center gap-1 px-1 py-2" aria-label="Assistant is typing">
      {[0, 1, 2].map((i) => (
        <span key={i} className="typing-dot inline-block h-2 w-2 rounded-full bg-ink-muted" />
      ))}
    </div>
  );
}
