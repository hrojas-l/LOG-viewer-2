import { create } from "zustand";
import type { LogFilters } from "@/types";

const DEFAULT_FILTERS: LogFilters = {
  tenantId: null,
  namespace: null,
  loadBalancer: null,
  logType: "access",
  timeRange: "1h",
  startTime: null,
  endTime: null,
  page: 1,
  pageSize: 100,
};

interface FilterState {
  filters: LogFilters;
  setFilter: <K extends keyof LogFilters>(key: K, value: LogFilters[K]) => void;
  resetFilters: () => void;
  setPage: (page: number) => void;
}

export const useFilterStore = create<FilterState>((set) => ({
  filters: DEFAULT_FILTERS,

  setFilter: (key, value) =>
    set((state) => ({
      filters: { ...state.filters, [key]: value, page: 1 },
    })),

  resetFilters: () => set({ filters: DEFAULT_FILTERS }),

  setPage: (page) =>
    set((state) => ({ filters: { ...state.filters, page } })),
}));
