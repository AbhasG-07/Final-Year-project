import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api, formatError } from "../services/api";
import type { AppConfig, ProviderStatus } from "../types/api";

interface AppContextValue {
  config: AppConfig | null;
  provider: ProviderStatus | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
}

const AppContext = createContext<AppContextValue>({
  config: null,
  provider: null,
  loading: true,
  error: null,
  refresh: async () => undefined,
});

export function AppProvider({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [provider, setProvider] = useState<ProviderStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      setError(null);
      const [nextConfig, nextProvider] = await Promise.all([
        api.getConfig(),
        api.getProviderStatus(),
      ]);
      setConfig(nextConfig);
      setProvider(nextProvider);
    } catch (err) {
      setError(formatError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const value = useMemo(
    () => ({ config, provider, loading, error, refresh }),
    [config, provider, loading, error, refresh],
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): AppContextValue {
  return useContext(AppContext);
}
