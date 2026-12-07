import React, { createContext, useContext, useEffect, useState } from "react";
import AsyncStorage from "@react-native-async-storage/async-storage";

const THEME_STORAGE_KEY = "@halalverify_dark_mode";

export const LightColors = {
  mode: "light",
  background: "#F4F7F6",
  surface: "#FFFFFF",
  surfaceElevated: "#EBF3F1",
  textPrimary: "#0F172A",
  textSecondary: "#475569",
  border: "#CBD5E1",
  primary: "#0F766E",
  primaryText: "#FFFFFF",
  halalBg: "#DCFCE7",
  halalText: "#166534",
  mushboohBg: "#FEF3C7",
  mushboohText: "#92400E",
  haramBg: "#FEE2E2",
  haramText: "#991B1B",
};

export const DarkColors = {
  mode: "dark",
  background: "#0B1215",
  surface: "#131F24",
  surfaceElevated: "#1B2B32",
  textPrimary: "#F1F5F9",
  textSecondary: "#94A3B8",
  border: "#263842",
  primary: "#14B8A6",
  primaryText: "#042F2E",
  halalBg: "#064E3B",
  halalText: "#6EE7B7",
  mushboohBg: "#78350F",
  mushboohText: "#FCD34D",
  haramBg: "#7F1D1D",
  haramText: "#FCA5A5",
};

const ThemeContext = createContext({
  isDark: false,
  colors: LightColors,
  toggleTheme: () => {},
});

export function ThemeProvider({ children }) {
  const [isDark, setIsDark] = useState(false);

  useEffect(() => {
    AsyncStorage.getItem(THEME_STORAGE_KEY)
      .then((saved) => {
        if (saved === "true") setIsDark(true);
      })
      .catch(() => {});
  }, []);

  const toggleTheme = async () => {
    const next = !isDark;
    setIsDark(next);
    try {
      await AsyncStorage.setItem(THEME_STORAGE_KEY, String(next));
    } catch (_) {}
  };

  const colors = isDark ? DarkColors : LightColors;

  return (
    <ThemeContext.Provider value={{ isDark, colors, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  return useContext(ThemeContext);
}
