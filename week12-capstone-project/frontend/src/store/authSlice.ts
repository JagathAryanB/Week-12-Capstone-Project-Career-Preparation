import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiRequest, User } from "../services/api";

interface AuthState {
  user: User | null;
  accessToken: string | null;
  loading: boolean;
  error: string | null;
}

const initialState: AuthState = {
  user: null,
  accessToken: localStorage.getItem("taskflow_access_token"),
  loading: false,
  error: null,
};

export const loginUser = createAsyncThunk(
  "auth/login",
  async (creds: { username_or_email: string; password: string }) => {
    return await apiRequest<{
      access_token: string;
      refresh_token: string;
      user: User;
    }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(creds),
    });
  }
);

export const registerUser = createAsyncThunk(
  "auth/register",
  async (payload: { email: string; username: string; full_name: string; password: string }) => {
    return await apiRequest<{
      access_token: string;
      refresh_token: string;
      user: User;
    }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }
);

export const oauthLogin = createAsyncThunk(
  "auth/oauth",
  async (payload: { provider: "github" | "google"; email: string; full_name: string }) => {
    return await apiRequest<{
      access_token: string;
      refresh_token: string;
      user: User;
    }>(`/api/v1/auth/oauth/${payload.provider}`, {
      method: "POST",
      body: JSON.stringify({ email: payload.email, full_name: payload.full_name }),
    });
  }
);

export const fetchCurrentUser = createAsyncThunk("auth/me", async () => {
  return await apiRequest<User>("/api/v1/auth/me");
});

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    logout(state) {
      state.user = null;
      state.accessToken = null;
      localStorage.removeItem("taskflow_access_token");
      localStorage.removeItem("taskflow_refresh_token");
    },
    clearAuthError(state) {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    const handleSuccess = (
      state: AuthState,
      action: { payload: { access_token: string; refresh_token: string; user: User } }
    ) => {
      state.loading = false;
      state.error = null;
      state.user = action.payload.user;
      state.accessToken = action.payload.access_token;
      localStorage.setItem("taskflow_access_token", action.payload.access_token);
      localStorage.setItem("taskflow_refresh_token", action.payload.refresh_token);
    };
    builder
      .addCase(loginUser.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(loginUser.fulfilled, handleSuccess)
      .addCase(loginUser.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || "Login failed";
      })
      .addCase(registerUser.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(registerUser.fulfilled, handleSuccess)
      .addCase(registerUser.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || "Registration failed";
      })
      .addCase(oauthLogin.fulfilled, handleSuccess)
      .addCase(fetchCurrentUser.fulfilled, (state, action) => {
        state.user = action.payload;
      })
      .addCase(fetchCurrentUser.rejected, (state) => {
        state.user = null;
        state.accessToken = null;
        localStorage.removeItem("taskflow_access_token");
      });
  },
});

export const { logout, clearAuthError } = authSlice.actions;
export default authSlice.reducer;

