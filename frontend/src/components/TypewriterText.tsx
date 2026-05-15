import { useEffect, useRef, useState } from "react";

type Props = {
  text: string;
  msPerChar?: number;
  onComplete?: () => void;
};

export function TypewriterText({ text, msPerChar = 10, onComplete }: Props) {
  const [shown, setShown] = useState("");
  const onCompleteRef = useRef(onComplete);
  onCompleteRef.current = onComplete;

  useEffect(() => {
    setShown("");
    if (!text) {
      onCompleteRef.current?.();
      return;
    }
    let i = 0;
    const id = window.setInterval(() => {
      i += 1;
      setShown(text.slice(0, i));
      if (i >= text.length) {
        window.clearInterval(id);
        onCompleteRef.current?.();
      }
    }, msPerChar);
    return () => window.clearInterval(id);
  }, [text, msPerChar]);

  return <span className="whitespace-pre-wrap">{shown}</span>;
}
