import { Radar } from "lucide-react";

type Tag = "entity" | "answer" | "citable";

interface Token {
  text: string;
  tag?: Tag;
}

const TAG_STYLES: Record<Tag, string> = {
  entity: "bg-citation/15 text-citation ring-1 ring-inset ring-citation/30",
  answer: "bg-signal/15 text-signal ring-1 ring-inset ring-signal/30",
  citable: "bg-amber-400/15 text-amber-300 ring-1 ring-inset ring-amber-400/30",
};

const TAG_LABEL: Record<Tag, string> = {
  entity: "ENTITY",
  answer: "ANSWERABLE",
  citable: "CITABLE",
};

// Static, illustrative content only -- no parsing actually happens here.
const PARAGRAPH: Token[] = [
  { text: "Fairweather Roasters" , tag: "entity" },
  { text: " is a " },
  { text: "specialty coffee roaster based in Austin, Texas", tag: "entity" },
  { text: ". " },
  { text: "Their beans are roasted in small batches every Tuesday and shipped within 24 hours", tag: "answer" },
  { text: ", which keeps the coffee measurably fresher than beans that sit in a warehouse. " },
  { text: "Founded in 2016 by two former baristas", tag: "citable" },
  { text: ", the company now sources directly from farms in Ethiopia, Colombia, and Guatemala." },
];

function Token({ token }: { token: Token }) {
  if (!token.tag) {
    return <span className="text-foreground/80">{token.text}</span>;
  }

  return (
    <span
      className={`relative rounded px-1 py-0.5 font-medium text-foreground ${TAG_STYLES[token.tag]}`}
    >
      {token.text}
      <sup className="ml-0.5 font-mono text-[9px] font-normal tracking-wide opacity-80">
        {TAG_LABEL[token.tag]}
      </sup>
    </span>
  );
}

export function ParseViewVisual() {
  return (
    <div className="relative w-full max-w-md overflow-hidden rounded-xl border border-border bg-surface shadow-2xl shadow-black/40">
      {/* Window chrome */}
      <div className="flex items-center gap-2 border-b border-border bg-surface-2 px-4 py-3">
        <div className="flex gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-white/10" />
          <span className="h-2.5 w-2.5 rounded-full bg-white/10" />
          <span className="h-2.5 w-2.5 rounded-full bg-white/10" />
        </div>
        <div className="ml-2 flex items-center gap-1.5 rounded bg-background/60 px-2 py-1 font-mono text-[11px] text-muted-foreground">
          <Radar className="h-3 w-3 text-signal" />
          parse-preview · fairweatherroasters.com
        </div>
      </div>

      {/* Content being "read" by an AI engine, with a scanning line sweeping over it */}
      <div className="relative px-5 py-6">
        <p className="font-sans text-[13px] leading-relaxed">
          {PARAGRAPH.map((token, i) => (
            <Token key={i} token={token} />
          ))}
        </p>

        <div
          aria-hidden
          className="pointer-events-none absolute inset-x-0 top-0 h-10 animate-scan-line bg-gradient-to-b from-signal/0 via-signal/10 to-signal/0"
        />
      </div>

      <div className="flex items-center justify-between border-t border-border bg-surface-2 px-5 py-3 font-mono text-[11px] text-muted-foreground">
        <span>3 signals detected</span>
        <span className="flex items-center gap-1.5">
          <span className="h-1.5 w-1.5 rounded-full bg-signal" />
          reading structure
        </span>
      </div>
    </div>
  );
}
