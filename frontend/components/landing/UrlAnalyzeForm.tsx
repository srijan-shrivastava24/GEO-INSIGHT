"use client";

import { useState, type FormEvent } from "react";
import { ArrowRight, Loader2, CheckCircle2, AlertCircle } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiError, requestAudit } from "@/lib/api";
import type { AuditResult } from "@/types/audit";

type SubmitState = "idle" | "loading" | "success" | "error";

function normalizeUrl(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed) return trimmed;
  if (!/^https?:\/\//i.test(trimmed)) {
    return `https://${trimmed}`;
  }
  return trimmed;
}

export function UrlAnalyzeForm() {
  const [url, setUrl] = useState("");
  const [state, setState] = useState<SubmitState>("idle");
  const [result, setResult] = useState<AuditResult | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!url.trim()) return;

    setState("loading");
    setErrorMessage(null);

    try {
      const normalized = normalizeUrl(url);
      const audit = await requestAudit(normalized);
      setResult(audit);
      setState("success");
    } catch (err) {
      const message =
        err instanceof ApiError
          ? err.message
          : "Couldn't reach the GEO Insight API. Is the backend running?";
      setErrorMessage(message);
      setState("error");
    }
  }

  return (
    <div id="analyze" className="w-full max-w-xl">
      <form
        onSubmit={handleSubmit}
        className="flex flex-col gap-3 sm:flex-row sm:items-center"
      >
        <Input
          type="text"
          inputMode="url"
          placeholder="yourbusiness.com"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          aria-label="Website URL to analyze"
          className="flex-1"
          required
        />
        <Button type="submit" disabled={state === "loading"} className="shrink-0">
          {state === "loading" ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Analyzing
            </>
          ) : (
            <>
              Analyze site
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </Button>
      </form>

      <p className="mt-2 text-xs text-muted-foreground">
        No sign-up required to see how the audit request works end-to-end.
      </p>

      {state === "success" && result && (
        <div className="mt-4 flex items-start gap-3 rounded-lg border border-signal/30 bg-signal/5 px-4 py-3 text-sm">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-signal" />
          <div>
            <p className="font-medium text-foreground">
              Request received for {result.url}
            </p>
            <p className="mt-0.5 text-muted-foreground">{result.message}</p>
          </div>
        </div>
      )}

      {state === "error" && errorMessage && (
        <div className="mt-4 flex items-start gap-3 rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
          <div>
            <p className="font-medium text-foreground">Couldn&apos;t submit that URL</p>
            <p className="mt-0.5 text-muted-foreground">{errorMessage}</p>
          </div>
        </div>
      )}
    </div>
  );
}
