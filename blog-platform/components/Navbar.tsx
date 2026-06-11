import React from "react";
import Link from "next/link";

interface NavbarProps {
  theme: string;
  toggleTheme: () => void;
  progress?: number;
}

export default function Navbar({ theme, toggleTheme, progress = 0 }: NavbarProps) {
  return (
    <header className="sticky top-0 z-50 w-full border-b border-slate-150 dark:border-slate-800/40 bg-white/80 dark:bg-slate-950/80 backdrop-blur-md transition-all duration-300">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        <Link
          href="/"
          className="flex items-center gap-2.5 hover:opacity-95 transition-opacity font-Outfit group"
        >
          <div className="relative flex items-center justify-center w-8 h-8">
            {/* Glow background on hover */}
            <div className="absolute inset-0 bg-gradient-to-tr from-violet-600 to-indigo-600 rounded-xl blur-md opacity-0 group-hover:opacity-35 transition-opacity duration-300"></div>
            <svg className="w-8 h-8 relative z-10 group-hover:scale-105 transition-transform duration-200 ease-out" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
              {/* Left loop */}
              <path d="M16 10C11.58 10 8 13.58 8 18C8 22.42 11.58 26 16 26C19.31 26 21 24 23 22" stroke="url(#nav-logo-grad-1)" strokeWidth="3" strokeLinecap="round" />
              {/* Right loop */}
              <path d="M16 22C20.42 22 24 18.42 24 14C24 9.58 20.42 6 16 6C12.69 6 11 8 9 10" stroke="url(#nav-logo-grad-2)" strokeWidth="3" strokeLinecap="round" />
              {/* Center node */}
              <circle cx="16" cy="16" r="2.5" fill="url(#nav-logo-grad-3)" />
              
              <defs>
                <linearGradient id="nav-logo-grad-1" x1="8" y1="10" x2="23" y2="26" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#a78bfa" />
                  <stop offset="1" stopColor="#818cf8" />
                </linearGradient>
                <linearGradient id="nav-logo-grad-2" x1="24" y1="14" x2="9" y2="10" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#60a5fa" />
                  <stop offset="1" stopColor="#c084fc" />
                </linearGradient>
                <linearGradient id="nav-logo-grad-3" x1="13" y1="13" x2="19" y2="19" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#fb7185" />
                  <stop offset="1" stopColor="#f472b6" />
                </linearGradient>
              </defs>
            </svg>
          </div>
          <span className="text-xl font-normal tracking-tight text-slate-850 dark:text-slate-100">
            insight<span className="font-semibold bg-gradient-to-r from-violet-600 via-purple-600 to-indigo-600 dark:from-violet-400 dark:via-purple-400 dark:to-indigo-400 bg-clip-text text-transparent">AI</span>
          </span>
        </Link>

        <div className="flex items-center gap-6">
          <Link
            href="/"
            className="hidden sm:inline-block text-sm font-medium text-slate-650 hover:text-violet-600 dark:text-slate-350 dark:hover:text-violet-400 transition-colors"
          >
            Insights
          </Link>
          <a
            href="http://127.0.0.1:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="hidden sm:inline-block text-sm font-medium text-slate-650 hover:text-violet-600 dark:text-slate-350 dark:hover:text-violet-400 transition-colors"
          >
            API
          </a>
          <button
            onClick={toggleTheme}
            className="w-10 h-10 rounded-xl flex items-center justify-center bg-slate-100 hover:bg-slate-200/80 dark:bg-slate-900 dark:hover:bg-slate-850 text-slate-850 dark:text-slate-100 border border-slate-200/40 dark:border-slate-800/40 hover:scale-105 transition-all duration-200 cursor-pointer"
            aria-label="Toggle theme"
          >
            {theme === "dark" ? (
              // Sun Icon
              <svg className="w-5 h-5 animate-pulse-soft" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                <path d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364-6.364l-.707.707M6.343 17.657l-.707.707m0-12.728l.707.707m11.314 11.314l.707.707M12 5a7 7 0 100 14 7 7 0 000-14z"></path>
              </svg>
            ) : (
              // Moon Icon
              <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                <path d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"></path>
              </svg>
            )}
          </button>
        </div>
      </div>

      {/* Scroll Reading Progress Bar */}
      {progress > 0 && (
        <div className="absolute bottom-0 left-0 w-full h-[2px] bg-slate-100 dark:bg-slate-900">
          <div
            className="h-full bg-gradient-to-r from-violet-500 to-purple-500 rounded-r-full transition-all duration-75"
            style={{ width: `${progress}%` }}
          ></div>
        </div>
      )}
    </header>
  );
}
