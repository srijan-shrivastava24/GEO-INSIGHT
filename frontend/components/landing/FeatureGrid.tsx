import type { LucideIcon } from "lucide-react";
import { BookMarked, Fingerprint, MessageSquareQuote } from "lucide-react";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

interface Feature {
  icon: LucideIcon;
  title: string;
  description: string;
  tag: string;
}

const FEATURES: Feature[] = [
  {
    icon: Fingerprint,
    tag: "ENTITY",
    title: "Entity clarity",
    description:
      "Whether an AI engine can tell exactly who you are, what you do, and where you operate -- not just infer it from context clues.",
  },
  {
    icon: MessageSquareQuote,
    tag: "ANSWERABLE",
    title: "Answerability",
    description:
      "Whether your content directly answers the questions people actually ask, in a form that's easy to lift into a generated answer.",
  },
  {
    icon: BookMarked,
    tag: "CITABLE",
    title: "Citation-worthiness",
    description:
      "Whether your claims are specific, sourced, and structured well enough for an AI engine to cite your page as the reference.",
  },
];

export function FeatureGrid() {
  return (
    <section id="what-we-check" className="container py-24">
      <div className="mx-auto max-w-2xl text-center">
        <h2 className="font-display text-3xl font-semibold tracking-tight sm:text-4xl">
          What a GEO audit looks at
        </h2>
        <p className="mt-4 text-muted-foreground">
          Traditional SEO optimizes for a ranked list of blue links. GEO
          optimizes for being the answer -- these are the three signals AI
          engines weigh most when deciding what to surface and cite.
        </p>
      </div>

      <div className="mt-14 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map((feature) => (
          <Card key={feature.title} className="bg-surface/60">
            <CardHeader>
              <div className="flex items-center justify-between">
                <span className="flex h-10 w-10 items-center justify-center rounded-md bg-signal/10 text-signal">
                  <feature.icon className="h-5 w-5" strokeWidth={2} />
                </span>
                <span className="font-mono text-[10px] tracking-wide text-muted-foreground">
                  {feature.tag}
                </span>
              </div>
              <CardTitle className="pt-2">{feature.title}</CardTitle>
            </CardHeader>
            <CardContent>
              <CardDescription>{feature.description}</CardDescription>
            </CardContent>
          </Card>
        ))}
      </div>
    </section>
  );
}
