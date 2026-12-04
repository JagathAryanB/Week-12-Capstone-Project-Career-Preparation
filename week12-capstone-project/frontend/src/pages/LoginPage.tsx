import React, { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { AppDispatch, RootState } from "../store";
import { clearAuthError, loginUser, oauthLogin, registerUser } from "../store/authSlice";

export const LoginPage: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { loading, error } = useSelector((s: RootState) => s.auth);

  const [mode, setMode] = useState<"login" | "register">("login");
  const [usernameOrEmail, setUsernameOrEmail] = useState("demo");
  const [password, setPassword] = useState("DemoPass123!");
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setValidationError(null);
    dispatch(clearAuthError());

    if (mode === "login") {
      if (!usernameOrEmail.trim() || !password) {
        setValidationError("Please enter both username/email and password.");
        return;
      }
      dispatch(loginUser({ username_or_email: usernameOrEmail, password }));
    } else {
      if (password.length < 8) {
        setValidationError("Password must be at least 8 characters.");
        return;
      }
      dispatch(registerUser({ email, username, full_name: fullName, password }));
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-100 p-4">
      <div className="w-full max-w-md rounded-3xl bg-slate-900 border border-slate-800 p-8 shadow-2xl">
        <div className="flex items-center gap-3 mb-6">
          <div className="h-10 w-10 rounded-xl bg-brand-600 text-white flex items-center justify-center font-extrabold text-lg">
            TF
          </div>
          <div>
            <h1 className="text-xl font-bold">TaskFlow Pro</h1>
            <p className="text-xs text-slate-400">Capstone Full-Stack Project Management</p>
          </div>
        </div>

        <div className="flex rounded-xl bg-slate-800 p-1 mb-6 text-xs font-medium">
          <button
            type="button"
            onClick={() => setMode("login")}
            className={`flex-1 py-2 rounded-lg transition ${
              mode === "login" ? "bg-brand-600 text-white" : "text-slate-400"
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => setMode("register")}
            className={`flex-1 py-2 rounded-lg transition ${
              mode === "register" ? "bg-brand-600 text-white" : "text-slate-400"
            }`}
          >
            Create Account
          </button>
        </div>

        {(validationError || error) && (
          <div
            role="alert"
            className="mb-4 rounded-xl bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs px-3.5 py-2.5"
          >
            {validationError || error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {mode === "login" ? (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Username or Email
                </label>
                <input
                  value={usernameOrEmail}
                  onChange={(e) => setUsernameOrEmail(e.target.value)}
                  required
                  className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3.5 py-2.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3.5 py-2.5 text-sm"
                />
              </div>
            </>
          ) : (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Full Name</label>
                <input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                  className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3.5 py-2.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Username</label>
                <input
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  required
                  className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3.5 py-2.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Email</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3.5 py-2.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Password (min 8 chars)
                </label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  minLength={8}
                  className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3.5 py-2.5 text-sm"
                />
              </div>
            </>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm transition disabled:opacity-50"
          >
            {loading ? "Authenticating..." : mode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>

        <div className="mt-5 pt-5 border-t border-slate-800 space-y-2">
          <p className="text-[11px] text-center text-slate-400">
            Demo credentials pre-filled: <code>demo</code> / <code>DemoPass123!</code>
          </p>
          <div className="grid grid-cols-2 gap-2 pt-1">
            <button
              type="button"
              onClick={() =>
                dispatch(
                  oauthLogin({
                    provider: "github",
                    email: "demo@taskflow-pro.example.com",
                    full_name: "Aryan Sharma",
                  })
                )
              }
              className="py-2 rounded-xl border border-slate-700 hover:bg-slate-800 text-xs font-medium"
            >
              OAuth: GitHub
            </button>
            <button
              type="button"
              onClick={() =>
                dispatch(
                  oauthLogin({
                    provider: "google",
                    email: "demo@taskflow-pro.example.com",
                    full_name: "Aryan Sharma",
                  })
                )
              }
              className="py-2 rounded-xl border border-slate-700 hover:bg-slate-800 text-xs font-medium"
            >
              OAuth: Google
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

