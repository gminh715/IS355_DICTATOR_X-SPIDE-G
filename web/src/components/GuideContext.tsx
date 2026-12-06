import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

const STORAGE_KEY = "xspide_guide_enabled";

interface GuideContextValue {
  guideEnabled: boolean;
  setGuideEnabled: (next: boolean) => void;
  toggleGuide: () => void;
  restartCount: number;
  restartGuide: () => void;
}

const GuideContext = createContext<GuideContextValue | null>(null);

function readInitialEnabled(): boolean {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (raw === "false") return false;
    if (raw === "true") return true;
  } catch {
    // Ignore storage failures in restricted contexts.
  }
  return true;
}

export function GuideProvider({ children }: { children: ReactNode }) {
  const [guideEnabled, setGuideEnabledState] = useState<boolean>(readInitialEnabled);
  const [restartCount, setRestartCount] = useState<number>(0);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, guideEnabled ? "true" : "false");
    } catch {
      // Ignore storage failures.
    }
  }, [guideEnabled]);

  const setGuideEnabled = useCallback((next: boolean) => {
    setGuideEnabledState(next);
    if (next) {
      setRestartCount((c) => c + 1);
    }
  }, []);

  const toggleGuide = useCallback(() => {
    setGuideEnabledState((prev) => {
      const next = !prev;
      if (next) {
        setRestartCount((c) => c + 1);
      }
      return next;
    });
  }, []);

  const restartGuide = useCallback(() => {
    setGuideEnabledState(true);
    setRestartCount((c) => c + 1);
  }, []);

  return (
    <GuideContext.Provider
      value={{
        guideEnabled,
        setGuideEnabled,
        toggleGuide,
        restartCount,
        restartGuide,
      }}
    >
      {children}
    </GuideContext.Provider>
  );
}

export function useGuide(): GuideContextValue {
  const ctx = useContext(GuideContext);
  if (!ctx) {
    throw new Error("useGuide must be used inside <GuideProvider>.");
  }
  return ctx;
}
