import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { AnswerFeedback, GeneratedQuestion } from "@/types";

export interface TurnResult {
  score: number;
  feedback: AnswerFeedback;
  answer: string;
}

interface InterviewState {
  sessionId: string | null;
  questions: GeneratedQuestion[];
  currentIndex: number;
  results: Record<number, TurnResult>;
  startSession: (sessionId: string, questions: GeneratedQuestion[]) => void;
  recordResult: (index: number, result: TurnResult) => void;
  goTo: (index: number) => void;
  reset: () => void;
}

/** Active mock-interview state; persisted so a refresh mid-session loses nothing. */
export const useInterview = create<InterviewState>()(
  persist(
    (set, get) => ({
      sessionId: null,
      questions: [],
      currentIndex: 0,
      results: {},
      startSession: (sessionId, questions) => {
        if (get().sessionId === sessionId) return; // refresh mid-session: keep progress
        set({ sessionId, questions, currentIndex: 0, results: {} });
      },
      recordResult: (index, result) =>
        set((s) => ({ results: { ...s.results, [index]: result } })),
      goTo: (index) => set({ currentIndex: index }),
      reset: () => set({ sessionId: null, questions: [], currentIndex: 0, results: {} }),
    }),
    { name: "wajih-interview" },
  ),
);
