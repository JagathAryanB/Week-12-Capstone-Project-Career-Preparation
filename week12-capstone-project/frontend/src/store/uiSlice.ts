import { createSlice, PayloadAction } from "@reduxjs/toolkit";
import { Language } from "../services/i18n";

export interface ToastMessage {
  id: string;
  text: string;
  tone: "success" | "error" | "info";
}

interface UiState {
  theme: "dark" | "light";
  language: Language;
  toasts: ToastMessage[];
}

const storedTheme = (localStorage.getItem("taskflow_theme") as "dark" | "light") || "dark";
const storedLang = (localStorage.getItem("taskflow_lang") as Language) || "en";

const initialState: UiState = {
  theme: storedTheme,
  language: storedLang,
  toasts: [],
};

const uiSlice = createSlice({
  name: "ui",
  initialState,
  reducers: {
    toggleTheme(state) {
      state.theme = state.theme === "dark" ? "light" : "dark";
      localStorage.setItem("taskflow_theme", state.theme);
    },
    setLanguage(state, action: PayloadAction<Language>) {
      state.language = action.payload;
      localStorage.setItem("taskflow_lang", state.language);
    },
    addToast(state, action: PayloadAction<Omit<ToastMessage, "id">>) {
      state.toasts.push({ id: `${Date.now()}-${Math.random()}`, ...action.payload });
    },
    dismissToast(state, action: PayloadAction<string>) {
      state.toasts = state.toasts.filter((t) => t.id !== action.payload);
    },
  },
});

export const { toggleTheme, setLanguage, addToast, dismissToast } = uiSlice.actions;
export default uiSlice.reducer;

