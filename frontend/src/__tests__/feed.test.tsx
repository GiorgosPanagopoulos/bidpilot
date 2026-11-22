import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { matchesApi } from "../api/matches";
import type { MatchResult, Tender } from "../api/types";
import { MatchCard } from "../components/feed/MatchCard";
import { filterMatches, useFeedStore } from "../store/feedStore";

function tender(id: string, over: Partial<Tender> = {}): Tender {
  return {
    id,
    source: "TED",
    title: `Διαγωνισμός ${id}`,
    cpv_codes: ["72212000"],
    budget: "120000.00",
    deadline: "2099-01-01T00:00:00Z",
    nuts: ["EL303"],
    description: "",
    raw_doc_uri: "https://ted.europa.eu/x.pdf",
    exclusion_flags: [],
    status: "open",
    ...over,
  };
}

function match(id: string, passed: boolean, t: Tender | null = tender(id)): MatchResult {
  return {
    tender_id: id,
    company_id: "acme",
    score: 0.7,
    semantic_score: 0.5,
    rule_score: 0.9,
    reasons: ["ίδια περιφέρεια (NUTS)"],
    eligibility: {
      passed,
      failed_criteria: passed ? [] : ["καμία επικάλυψη CPV"],
      warnings: [],
      rule_version: "v1",
    },
    tender: t,
  };
}

const none = { eligibleOnly: false, statusFilter: "", cpvFilter: "" } as const;

describe("filterMatches", () => {
  const all = [
    match("a", true),
    match("b", false, tender("b", { cpv_codes: ["45000000"], status: "closed" })),
  ];

  it("keeps everything with no filters", () => {
    expect(filterMatches(all, none)).toHaveLength(2);
  });

  it("drops ineligible when asked", () => {
    expect(filterMatches(all, { ...none, eligibleOnly: true }).map((m) => m.tender_id)).toEqual([
      "a",
    ]);
  });

  it("matches CPV hierarchically by prefix", () => {
    expect(filterMatches(all, { ...none, cpvFilter: "72000000" }).map((m) => m.tender_id)).toEqual([
      "a",
    ]);
  });

  it("filters by tender status", () => {
    expect(filterMatches(all, { ...none, statusFilter: "closed" }).map((m) => m.tender_id)).toEqual(
      ["b"],
    );
  });
});

describe("feedStore.fetchMatches", () => {
  beforeEach(() => useFeedStore.getState().reset());
  afterEach(() => vi.restoreAllMocks());

  it("sends one request for concurrent and repeated calls", async () => {
    const list = vi.spyOn(matchesApi, "list").mockResolvedValue([match("a", true)]);
    const { fetchMatches } = useFeedStore.getState();

    await Promise.all([fetchMatches("acme"), fetchMatches("acme")]);
    await fetchMatches("acme");

    expect(list).toHaveBeenCalledTimes(1);
    expect(useFeedStore.getState().matches).toHaveLength(1);
  });
});

describe("MatchCard", () => {
  it("shows the embedded tender title", () => {
    render(
      <MemoryRouter>
        <MatchCard match={match("a", true)} onOpen={() => {}} />
      </MemoryRouter>,
    );
    expect(screen.getByText("Διαγωνισμός a")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Άνοιγμα/ })).toBeInTheDocument();
  });

  it("falls back to the id when the tender is gone", () => {
    render(
      <MemoryRouter>
        <MatchCard match={match("zz-1", false, null)} onOpen={() => {}} />
      </MemoryRouter>,
    );
    expect(screen.getByText("zz-1")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Άνοιγμα/ })).toBeNull();
  });
});
