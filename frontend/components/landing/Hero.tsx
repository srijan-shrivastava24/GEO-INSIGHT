import { Sparkles } from "lucide-react";

import { ParseViewVisual } from "@/components/landing/ParseViewVisual";
import { UrlAnalyzeForm } from "@/components/landing/UrlAnalyzeForm";

export function Hero() {
  return (
    <section id="top" className="relative overflow-hidden border-b border-border/60">
      <div className="bg-grid pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,black,transparent)]" />

      <div className="container relative grid gap-16 py-20 lg:grid-cols-[1.1fr_1fr] lg:items-center lg:py-28">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-xs text-muted-foreground">
            <Sparkles className="h-3.5 w-3.5 text-signal" />
            Built for the era of AI-generated answers
          </div>

          <h1 className="mt-6 font-display text-4xl font-semibold leading-[1.1] tracking-tight sm:text-5xl lg:text-6xl">
            See your site the way{" "}
            <span className="text-signal">an AI engine</span> reads it.
          </h1>

          <p className="mt-6 max-w-lg text-lg text-muted-foreground">
            ChatGPT, Perplexity, and Google AI Overviews don&apos;t rank your
            page -- they read it, extract from it, and decide whether to
            quote you. GEO Insight audits your site for exactly that.
          </p>

          <div className="mt-10">
            <UrlAnalyzeForm />
          </div>
        </div>

        <div className="flex justify-center lg:justify-end">
          <ParseViewVisual />
        </div>
      </div>
    </section>
  );
}
