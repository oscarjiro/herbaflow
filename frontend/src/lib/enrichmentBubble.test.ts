import { describe, expect, it } from "vitest";
import { groupTermsBySource, buildEnrichmentBubble } from "./enrichmentBubble";

const terms = [
  { source: "GO:BP", name: "apoptotic process", p_value: 1e-8, intersection_size: 12 },
  { source: "GO:BP", name: "inflammatory response", p_value: 1e-4, intersection_size: 5 },
  { source: "KEGG", name: "PI3K-Akt signaling", p_value: 1e-6, intersection_size: 9 },
];

describe("enrichmentBubble", () => {
  it("groups by real enum source keys, labeled, only present categories", () => {
    const groups = groupTermsBySource(terms);
    expect(groups.map((g) => g.source)).toEqual(["GO:BP", "KEGG"]);
    expect(groups[0]!.label).toBe("Biological Process");
    expect(groups.find((g) => g.source === "GO:MF")).toBeUndefined();
  });
  it("uses an honest legacy significance axis without a redundant colorbar", () => {
    const plot = buildEnrichmentBubble(terms.filter((t) => t.source === "GO:BP"));
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const [trace] = plot.data as any[];
    expect(plot.xTitle).toContain("GeneRatio unavailable");
    expect(trace.x[0]).toBeCloseTo(8);
    expect(trace.marker.size).toEqual([12, 5]);
    expect(trace.marker.showscale).toBe(false);
  });

  it("uses the per-term denominator, intersection count, and significance", () => {
    const plot = buildEnrichmentBubble([
      { ...terms[0]!, query_size: 16 },
      { ...terms[1]!, query_size: 25 },
    ]);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const [trace] = plot.data as any[];
    expect(plot.xTitle).toContain("GeneRatio");
    expect(trace.x).toEqual([0.75, 0.2]);
    expect(trace.marker.size).toEqual([12, 5]);
    expect(trace.marker.color).toEqual([8, 4]);
    expect(trace.marker.colorscale).toBe("Viridis");
    expect(trace.marker.showscale).toBe(true);
  });

  it("keeps distinct rows for terms sharing a display name", () => {
    const plot = buildEnrichmentBubble([
      { ...terms[1]!, name: "same label", query_size: 25 },
      { ...terms[0]!, name: "same label", query_size: 16 },
    ]);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const [trace] = plot.data as any[];
    expect(plot.yTickLabels).toEqual(["same label", "same label"]);
    expect(trace.y).toEqual([0, 1]);
    expect(trace.x).toEqual([0.75, 0.2]);
  });

  it("does not fabricate a denominator or drop a zero adjusted p-value", () => {
    const plot = buildEnrichmentBubble([
      { ...terms[0]!, query_size: 0, p_value: 0 },
      { ...terms[1]!, p_value: -1 },
    ]);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const [trace] = plot.data as any[];
    expect(plot.pointCount).toBe(1);
    expect(plot.xTitle).toContain("GeneRatio unavailable");
    expect(trace.x).toEqual([300]);
  });
});
