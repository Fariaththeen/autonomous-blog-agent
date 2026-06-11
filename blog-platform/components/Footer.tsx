import React from "react";
import Link from "next/link";

export default function Footer() {
  return (
    <footer className="w-full border-t border-slate-200/50 dark:border-slate-800/50 bg-white dark:bg-slate-950 py-16 text-sm text-slate-500 dark:text-slate-400 mt-auto transition-colors duration-300">
      <div className="max-w-7xl mx-auto px-6 grid grid-cols-1 md:grid-cols-12 gap-10">
        
        {/* Brand column */}
        <div className="md:col-span-5 space-y-4">
          <Link href="/" className="flex items-center gap-2.5 hover:opacity-95 transition-opacity font-Outfit group">
            <div className="relative flex items-center justify-center w-8 h-8">
              {/* Glow background on hover */}
              <div className="absolute inset-0 bg-gradient-to-tr from-violet-600 to-indigo-600 rounded-xl blur-md opacity-0 group-hover:opacity-35 transition-opacity duration-300"></div>
              <svg className="w-8 h-8 relative z-10 group-hover:scale-105 transition-transform duration-200 ease-out" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
                {/* Left loop */}
                <path d="M16 10C11.58 10 8 13.58 8 18C8 22.42 11.58 26 16 26C19.31 26 21 24 23 22" stroke="url(#footer-logo-grad-1)" strokeWidth="3" strokeLinecap="round" />
                {/* Right loop */}
                <path d="M16 22C20.42 22 24 18.42 24 14C24 9.58 20.42 6 16 6C12.69 6 11 8 9 10" stroke="url(#footer-logo-grad-2)" strokeWidth="3" strokeLinecap="round" />
                {/* Center node */}
                <circle cx="16" cy="16" r="2.5" fill="url(#footer-logo-grad-3)" />
                
                <defs>
                  <linearGradient id="footer-logo-grad-1" x1="8" y1="10" x2="23" y2="26" gradientUnits="userSpaceOnUse">
                    <stop stopColor="#a78bfa" />
                    <stop offset="1" stopColor="#818cf8" />
                  </linearGradient>
                  <linearGradient id="footer-logo-grad-2" x1="24" y1="14" x2="9" y2="10" gradientUnits="userSpaceOnUse">
                    <stop stopColor="#60a5fa" />
                    <stop offset="1" stopColor="#c084fc" />
                  </linearGradient>
                  <linearGradient id="footer-logo-grad-3" x1="13" y1="13" x2="19" y2="19" gradientUnits="userSpaceOnUse">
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
          <p className="text-slate-500 dark:text-slate-400 text-sm leading-relaxed max-w-sm">
            An autonomous, self-synthesizing insights engine. Powered by advanced LangGraph agent chains, real-time news discovery, parallel search, and local verification loops.
          </p>
        </div>

        {/* Resources column */}
        <div className="md:col-span-3 space-y-4">
          <h4 className="font-bold text-slate-900 dark:text-slate-200 uppercase tracking-wider text-xs">
            Resources
          </h4>
          <ul className="space-y-2.5">
            <li>
              <Link href="/" className="hover:text-violet-600 dark:hover:text-violet-400 transition-colors">
                Blog Catalog
              </Link>
            </li>
            <li>
              <a href="https://github.com/langchain-ai/langgraph" target="_blank" rel="noopener noreferrer" className="hover:text-violet-600 dark:hover:text-violet-400 transition-colors">
                LangGraph Core
              </a>
            </li>
            <li>
              <a href="https://nextjs.org" target="_blank" rel="noopener noreferrer" className="hover:text-violet-600 dark:hover:text-violet-400 transition-colors">
                Next.js Platform
              </a>
            </li>
          </ul>
        </div>

        {/* Stack column */}
        <div className="md:col-span-4 space-y-4">
          <h4 className="font-bold text-slate-900 dark:text-slate-200 uppercase tracking-wider text-xs">
            Orchestration Stack
          </h4>
          <div className="flex flex-wrap gap-2">
            {["LangGraph", "Groq Llama 3.3", "Tavily AI", "Stable Diffusion XL", "Next.js 16", "Tailwind CSS v4"].map((tech, idx) => (
              <span 
                key={idx} 
                className="inline-block px-2.5 py-1 bg-violet-50/40 dark:bg-violet-950/20 border border-violet-100/30 dark:border-violet-900/30 text-violet-750 dark:text-violet-400 text-xs font-semibold rounded-lg"
              >
                {tech}
              </span>
            ))}
          </div>
        </div>

      </div>

      <div className="max-w-7xl mx-auto px-6 border-t border-slate-200/30 dark:border-slate-800/30 mt-12 pt-8 flex flex-col sm:flex-row justify-between items-center gap-4 text-xs">
        <p>© 2026 AI Blog Hub. All rights reserved.</p>
        <p className="text-slate-400 dark:text-slate-550">
          Synthesized by Autonomous Agent threads.
        </p>
      </div>
    </footer>
  );
}
