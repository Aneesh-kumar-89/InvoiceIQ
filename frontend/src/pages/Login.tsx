import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, setToken } from "../api";

export default function Login() {
  const nav = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [f, setF] = useState({ email: "", password: "", full_name: "" });
  const [err, setErr] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");

    try {
      const r = await api(`/api/auth/${mode}`, {
        method: "POST",
        json:
          mode === "login"
            ? { email: f.email, password: f.password }
            : f,
      });

      setToken(r.access_token);
      nav("/");
    } catch (x: any) {
      setErr(x.message);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#080812] px-4 py-10 text-white">

      {/* Background glow effects */}
      <div className="pointer-events-none absolute -left-40 -top-40 h-[500px] w-[500px] rounded-full bg-purple-700/10 blur-[130px]" />
      <div className="pointer-events-none absolute -bottom-40 -right-40 h-[500px] w-[500px] rounded-full bg-violet-500/10 blur-[130px]" />

      {/* Main container */}
      <div className="relative z-10 w-full max-w-md">

        {/* Logo */}
        <div className="mb-8 flex flex-col items-center">
          <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-purple-500/30 bg-purple-500/10 shadow-[0_0_30px_rgba(139,92,246,0.15)]">
            <svg
              width="34"
              height="34"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.6"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="text-purple-400"
            >
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <path d="M14 2v6h6" />
              <path d="M8 13h8" />
              <path d="M8 17h5" />
              <path d="M8 9h2" />
            </svg>
          </div>

          <h1 className="text-3xl font-bold tracking-tight">
            Invoice<span className="text-purple-400">IQ</span>
          </h1>

          <p className="mt-2 text-sm text-gray-400">
            Intelligent invoice management
          </p>
        </div>

        {/* Login card */}
        <div className="rounded-2xl border border-white/[0.08] bg-[#11111e]/90 p-7 shadow-2xl backdrop-blur-xl sm:p-8">

          {/* Header */}
          <div className="mb-7">
            <h2 className="text-2xl font-semibold tracking-tight">
              {mode === "login" ? "Welcome back" : "Create your account"}
            </h2>

            <p className="mt-2 text-sm text-gray-400">
              {mode === "login"
                ? "Sign in to access your workspace."
                : "Get started with your InvoiceIQ workspace."}
            </p>
          </div>

          {/* Form */}
          <form onSubmit={submit} className="space-y-4">

            {mode === "register" && (
              <div>
                <label className="mb-2 block text-sm text-gray-300">
                  Full name
                </label>

                <input
                  className="w-full rounded-xl border border-white/[0.08] bg-[#0b0b16] px-4 py-3 text-sm text-white outline-none transition placeholder:text-gray-600 focus:border-purple-500/60 focus:ring-2 focus:ring-purple-500/10"
                  placeholder="Enter your full name"
                  value={f.full_name}
                  onChange={(e) =>
                    setF({ ...f, full_name: e.target.value })
                  }
                />
              </div>
            )}

            {/* Email */}
            <div>
              <label className="mb-2 block text-sm text-gray-300">
                Email address
              </label>

              <input
                className="w-full rounded-xl border border-white/[0.08] bg-[#0b0b16] px-4 py-3 text-sm text-white outline-none transition placeholder:text-gray-600 focus:border-purple-500/60 focus:ring-2 focus:ring-purple-500/10"
                type="email"
                placeholder="you@company.com"
                required
                value={f.email}
                onChange={(e) =>
                  setF({ ...f, email: e.target.value })
                }
              />
            </div>

            {/* Password */}
            <div>
              <label className="mb-2 block text-sm text-gray-300">
                Password
              </label>

              <input
                className="w-full rounded-xl border border-white/[0.08] bg-[#0b0b16] px-4 py-3 text-sm text-white outline-none transition placeholder:text-gray-600 focus:border-purple-500/60 focus:ring-2 focus:ring-purple-500/10"
                type="password"
                placeholder="Enter your password"
                required
                value={f.password}
                onChange={(e) =>
                  setF({ ...f, password: e.target.value })
                }
              />
            </div>

            {/* Error */}
            {err && (
              <div
                role="alert"
                className="rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2 text-sm text-red-400"
              >
                {err}
              </div>
            )}

            {/* Submit */}
            <button
              type="submit"
              className="group relative w-full overflow-hidden rounded-xl bg-gradient-to-r from-purple-600 to-violet-500 py-3 font-medium text-white shadow-lg shadow-purple-900/20 transition hover:from-purple-500 hover:to-violet-400 hover:shadow-purple-900/40 active:scale-[0.99]"
            >
              {mode === "login" ? "Sign in to InvoiceIQ" : "Create account"}
            </button>
          </form>

          {/* Toggle */}
          <div className="mt-6 border-t border-white/[0.06] pt-5 text-center">
            <p className="text-sm text-gray-400">
              {mode === "login"
                ? "Don't have an account?"
                : "Already have an account?"}
            </p>

            <button
              type="button"
              className="mt-2 text-sm font-medium text-purple-400 transition hover:text-purple-300"
              onClick={() =>
                setMode(mode === "login" ? "register" : "login")
              }
            >
              {mode === "login"
                ? "Create an account →"
                : "← Back to sign in"}
            </button>
          </div>
        </div>

        {/* Footer */}
        <p className="mt-6 text-center text-xs text-gray-600">
          Secure workspace · Powered by InvoiceIQ
        </p>
      </div>
    </div>
  );
}
