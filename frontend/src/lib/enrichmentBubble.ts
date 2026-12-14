import type { Data } from "plotly.js";
import { ENRICHMENT_PLOT } from "@/contract";
import { ENRICHMENT_SOURCE_LABELS } from "@/contract/labels";

export type EnrichmentDotEntry = {
  source: string;
  name: string;
  p_value: number;
  intersection_size: number;
  query_size?: number | null;
};

// Deterministic enum order; only categories with valid terms are returned.
const SOURCE_ORDER = ["GO:BP", "GO:MF", "GO:CC", "KEGG", "REAC", "WP"];

function plottable(t: EnrichmentDotEntry): boolean {
  return (
    Number.isFinite(t.p_value) &&
    t.p_value >= 0 &&
    t.p_value <= 1 &&
    Number.isInteger(t.intersection_size) &&
    t.intersection_size >= 0
  );
}

export function groupTermsBySource(
  terms: EnrichmentDotEntry[],
): { source: string; label: string; terms: EnrichmentDotEntry[] }[] {
  return SOURCE_ORDER.map((source) => ({
    source,
    label: ENRICHMENT_SOURCE_LABELS[source] ?? source,
    terms: terms.filter((t) => t.source === source && plottable(t)),
  })).filter((g) => g.terms.length > 0);
}

function geneRatio(t: EnrichmentDotEntry): number | null {
  const q = t.query_size;
  return typeof q === "number" && Number.isInteger(q) && q > 0 && t.intersection_size <= q
    ? t.intersection_size / q
    : null;
}

/** Match the static export: provider GeneRatio, count by marker area, and adjusted-p
 * significance by color. Legacy terms with no valid denominator use one explicitly
 * labeled significance axis for the category, without a redundant colorbar.
 */
export function buildEnrichmentBubble(terms: EnrichmentDotEntry[]): {
  data: Data[];
  xTitle: string;
  pointCount: number;
  yTickLabels: string[];
} {
  const spec = ENRICHMENT_PLOT;
  const top = terms.filter(plottable).sort((a, b) => a.p_value - b.p_value).slice(0, spec.max_terms);
  const ratios = top.map(geneRatio);
  const useRatio = ratios.every((r) => r !== null);
  const significance = top.map((t) => -Math.log10(Math.max(t.p_value, spec.p_floor)));
  return {
    xTitle: useRatio ? spec.ratio_label : spec.legacy_label,
    pointCount: top.length,
    yTickLabels: top.map((t) => t.name),
    data: [
      {
        type: "scatter",
        mode: "markers",
        x: useRatio ? ratios.map((r) => r!) : significance,
        // Separate rows even when distinct terms share a display name.
        y: top.map((_, i) => i),
        text: top.map(
          (t) => `${t.name}<br>genes: ${t.intersection_size}<br>adjusted p: ${t.p_value.toExponential(3)}`,
        ),
        hovertemplate: useRatio
          ? "%{text}<br>GeneRatio: %{x:.3f}<extra></extra>"
          : "%{text}<br>-log10 adjusted p: %{x:.2f}<extra></extra>",
        marker: {
          size: top.map((t) => t.intersection_size),
          sizemode: "area",
          sizeref: Math.max(...top.map((t) => t.intersection_size), 1) / 400,
          sizemin: 6,
          ...(useRatio
            ? {
                color: significance,
                colorscale: spec.palette,
                reversescale: true,
                showscale: true,
                colorbar: { title: { text: spec.color_label } },
              }
            : { color: spec.legacy_color, showscale: false }),
        },
      },
    ],
  };
}
