import { Link2, ScanSearch, ClipboardList } from "lucide-react";

const STEPS = [
  {
    number: "01",
    icon: Link2,
    title: "Paste a URL",
    description: "Drop in any page on your site -- a homepage, a product page, or a blog post.",
  },
  {
    number: "02",
    icon: ScanSearch,
    title: "We read it the way an AI engine would",
    description:
      "Structure, entities, and claims get parsed the same way a generative engine would before deciding what to cite.",
  },
  {
    number: "03",
    icon: ClipboardList,
    title: "Get a plain-language report",
    description:
      "See specifically what's holding your page back from being surfaced -- and what to fix first.",
  },
] as const;

export function HowItWorks() {
  return (
    <section id="how-it-works" className="border-t border-border/60 bg-surface/30">
      <div className="container py-24">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="font-display text-3xl font-semibold tracking-tight sm:text-4xl">
            How an audit works
          </h2>
        </div>

        <div className="relative mt-14 grid gap-10 sm:grid-cols-3">
          {STEPS.map((step) => (
            <div key={step.number} className="relative">
              <div className="flex items-center gap-3">
                <span className="font-mono text-sm text-signal/70">{step.number}</span>
                <span className="h-px flex-1 bg-border" />
                <step.icon className="h-4 w-4 text-muted-foreground" />
              </div>
              <h3 className="mt-4 font-display text-lg font-semibold">{step.title}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{step.description}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
