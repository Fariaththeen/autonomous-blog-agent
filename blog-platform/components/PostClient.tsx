"use client";

import React, { useState, useEffect } from "react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import Link from "next/link";

interface Section {
  heading: string;
  content: string;
}

interface FAQ {
  question: string;
  answer: string;
}

interface Observability {
  readability_grade: string;
  primary_keyword: string;
  secondary_keywords: string[];
  keyword_clusters: Record<string, string[]>;
  internal_linking_suggestions: string[];
}

interface PostData {
  title: string;
  slug: string;
  category: string;
  featured_image: string | null;
  meta_description: string;
  sections: Section[];
  faq_schema: FAQ[];
  observability: Observability;
}

interface PostClientProps {
  post: PostData;
}

export default function PostClient({ post }: PostClientProps) {
  const [theme, setTheme] = useState<string>("light");
  const [activeFaq, setActiveFaq] = useState<number | null>(null);
  const [scrollProgress, setScrollProgress] = useState<number>(0);

  useEffect(() => {
    const savedTheme = localStorage.getItem("theme");
    if (savedTheme) {
      setTheme(savedTheme);
      document.documentElement.classList.toggle("dark", savedTheme === "dark");
    } else if (window.matchMedia("(prefers-color-scheme: dark)").matches) {
      setTheme("dark");
      document.documentElement.classList.add("dark");
    }

    const handleScroll = () => {
      const totalScrollHeight = document.documentElement.scrollHeight - window.innerHeight;
      if (totalScrollHeight > 0) {
        const pct = (window.scrollY / totalScrollHeight) * 100;
        setScrollProgress(pct);
      }
    };
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  const toggleTheme = () => {
    const nextTheme = theme === "dark" ? "light" : "dark";
    setTheme(nextTheme);
    localStorage.setItem("theme", nextTheme);
    document.documentElement.classList.toggle("dark", nextTheme === "dark");
  };

  const toggleFaq = (index: number) => {
    setActiveFaq(activeFaq === index ? null : index);
  };

  const imageUrl = post.featured_image ? `/images/${post.featured_image}` : null;

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors duration-300 relative">
      {/* Decorative Glowing Mesh Layer */}
      <div className="mesh-bg opacity-75"></div>

      <Navbar theme={theme} toggleTheme={toggleTheme} progress={scrollProgress} />
      
      {/* Navigation Breadcrumb */}
      <div className="max-w-6xl mx-auto w-full px-6 pt-8 relative z-10">
        <Link 
          href="/" 
          className="inline-flex items-center text-xs font-bold text-slate-500 hover:text-indigo-600 dark:text-slate-400 dark:hover:text-indigo-400 gap-2 transition-colors group uppercase tracking-wider"
        >
          <svg className="w-3.5 h-3.5 group-hover:-translate-x-1 transition-transform" fill="none" stroke="currentColor" strokeWidth="2.5" viewBox="0 0 24 24">
            <path d="M10 19l-7-7m0 0l7-7m-7 7h18"></path>
          </svg>
          Back to Insights Hub
        </Link>
      </div>

      <main className="max-w-6xl mx-auto w-full px-6 py-10 flex-grow grid grid-cols-1 lg:grid-cols-12 gap-12 relative z-10">
        
        {/* Left Column: Premium Readable Article Area */}
        <article className="lg:col-span-8 space-y-10">
          <header className="space-y-4">
            <span className="text-xs font-bold text-violet-650 dark:text-violet-400 tracking-wide uppercase">
              {post.category}
            </span>
            <h1 className="font-extrabold text-3xl sm:text-4xl md:text-5xl leading-tight font-Outfit text-slate-850 dark:text-white tracking-tight">
              {post.title}
            </h1>
            <div className="flex items-center gap-3 text-xs text-slate-400 dark:text-slate-500 font-semibold uppercase tracking-wider">
              <span>Published June 2026</span>
              <span>•</span>
              <span>5 min read</span>
              <span>•</span>
              <span className="text-violet-500 dark:text-violet-400 font-bold">Self-Audited Post</span>
            </div>
          </header>

          {/* Banner image */}
          {imageUrl && (
            <div className="border border-slate-200/50 dark:border-slate-800/50 rounded-3xl overflow-hidden shadow-md max-h-[460px]">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img 
                src={imageUrl} 
                alt={post.title} 
                className="w-full h-full object-cover" 
              />
            </div>
          )}

          {/* Premium styled body sections */}
          <div className="text-slate-705 dark:text-slate-300 text-base sm:text-lg leading-relaxed font-sans space-y-10 font-light">
            {post.sections.map((section, idx) => (
              <section key={idx} className="space-y-5">
                {section.heading && (
                  <h2 className="font-bold text-xl sm:text-2xl tracking-tight text-slate-900 dark:text-white font-Outfit mt-10 flex items-center gap-2">
                    <span className="w-1.5 h-6 bg-gradient-to-b from-violet-500 to-purple-500 rounded-full"></span>
                    {section.heading}
                  </h2>
                )}
                
                {/* Parse blockquotes vs normal paragraphs */}
                {section.content.split("\n\n").map((para, pIdx) => {
                  const isQuote = para.trim().startsWith(">") || para.trim().startsWith('"');
                  if (isQuote) {
                    return (
                      <blockquote 
                        key={pIdx} 
                        className="pl-6 border-l-4 border-violet-500 font-Outfit italic text-lg sm:text-xl text-slate-700 dark:text-slate-300 bg-violet-50/20 dark:bg-violet-950/10 p-5 rounded-r-xl"
                      >
                        {para.replace(/^>\s*/, "").replace(/^"\s*/, "").replace(/"\s*$/, "")}
                      </blockquote>
                    );
                  }
                  
                  return (
                    <p key={pIdx} className="leading-relaxed font-light">
                      {/* Parse citations formatted as markdown links */}
                      {para.split(/(\[.*?\]\(.*?\))/g).map((token, tIdx) => {
                        const match = token.match(/\[(.*?)\]\((.*?)\)/);
                        if (match) {
                          return (
                            <a
                              key={tIdx}
                              href={match[2]}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-violet-600 dark:text-violet-400 font-semibold hover:underline bg-violet-500/[0.04] px-1 py-0.5 rounded border border-violet-500/10"
                            >
                              {match[1]}
                            </a>
                          );
                        }
                        return token;
                      })}
                    </p>
                  );
                })}
              </section>
            ))}
          </div>

          {/* Interactive Accordion FAQs */}
          {post.faq_schema && post.faq_schema.length > 0 && (
            <section className="pt-12 border-t border-slate-200/50 dark:border-slate-800/50 space-y-8">
              <h2 className="text-2xl font-bold font-Outfit text-slate-900 dark:text-white">
                Frequently Asked Questions
              </h2>
              
              <div className="space-y-4">
                {post.faq_schema.map((faq, idx) => (
                  <div 
                    key={idx} 
                    className="bg-white/60 dark:bg-slate-900/40 border border-slate-200/60 dark:border-slate-800/60 rounded-2xl overflow-hidden shadow-sm backdrop-blur-sm"
                  >
                    <button
                      onClick={() => toggleFaq(idx)}
                      className="w-full px-6 py-5 text-left font-bold text-base sm:text-lg flex justify-between items-center text-slate-850 dark:text-slate-100 hover:text-violet-600 dark:hover:text-violet-400 transition-colors outline-none cursor-pointer"
                    >
                      <span>{faq.question}</span>
                      <span className={`text-violet-500 text-xl font-normal transition-transform duration-300 ${activeFaq === idx ? "rotate-45" : ""}`}>
                        +
                      </span>
                    </button>
                    
                    <div 
                      className={`transition-all duration-300 overflow-hidden ${
                        activeFaq === idx 
                          ? "max-h-72 border-t border-slate-200/30 dark:border-slate-800/30" 
                          : "max-h-0"
                      }`}
                    >
                      <p className="px-6 py-5 text-slate-500 dark:text-slate-400 text-sm sm:text-base leading-relaxed font-light">
                        {faq.answer}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}
        </article>

        {/* Right Column: Sticky SaaS Observability Panel */}
        <aside className="lg:col-span-4 space-y-6 lg:sticky lg:top-24 h-fit">
          
          {/* Metadata Analytics Card */}
          <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/60 dark:border-slate-800/60 rounded-2xl p-6 shadow-sm backdrop-blur-md space-y-6">
            <h3 className="font-bold text-xs text-slate-400 dark:text-slate-500 uppercase tracking-widest pb-3 border-b border-slate-200/50 dark:border-slate-800/50">
              🤖 Agent Analytics
            </h3>
            
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 bg-slate-500/[0.03] dark:bg-slate-550/[0.03] border border-slate-200/30 dark:border-slate-800/30 rounded-xl p-4 text-center">
                <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-1">
                  Readability Score
                </span>
                <span className="font-extrabold text-lg text-violet-650 dark:text-violet-405 font-Outfit">
                  {post.observability?.readability_grade || "Grade A"}
                </span>
              </div>
              
              <div className="col-span-2 bg-slate-500/[0.03] dark:bg-slate-550/[0.03] border border-slate-200/30 dark:border-slate-800/30 rounded-xl p-4">
                <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-1.5">
                  Primary Keyword
                </span>
                <span className="inline-block px-2.5 py-1 bg-violet-50/50 dark:bg-violet-950/20 text-violet-650 dark:text-violet-400 text-xs font-semibold rounded-lg border border-violet-200/30 dark:border-violet-800/30 break-all">
                  {post.observability?.primary_keyword}
                </span>
              </div>
            </div>

            <div>
              <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-2">
                Secondary Keywords
              </span>
              <div className="flex flex-wrap gap-1.5">
                {post.observability?.secondary_keywords?.map((kw, idx) => (
                  <span 
                    key={idx} 
                    className="inline-block px-2 py-0.5 bg-slate-50 dark:bg-slate-950 border border-slate-200/60 dark:border-slate-800/60 text-slate-500 dark:text-slate-400 text-xs font-semibold rounded-md"
                  >
                    {kw}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Collapsible Keyword Clusters widget */}
          {post.observability?.keyword_clusters && Object.keys(post.observability.keyword_clusters).length > 0 && (
            <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/60 dark:border-slate-800/60 rounded-2xl p-6 shadow-sm backdrop-blur-md">
              <h3 className="font-bold text-xs text-slate-400 dark:text-slate-500 uppercase tracking-widest pb-3 mb-4 border-b border-slate-200/50 dark:border-slate-800/50">
                📈 Semantic Clusters
              </h3>
              
              <div className="space-y-4">
                {Object.entries(post.observability.keyword_clusters).map(([clusterName, keywords], idx) => (
                  <div key={idx} className="space-y-1.5">
                    <span className="text-[10px] font-bold text-violet-500 dark:text-violet-400 uppercase tracking-wider">
                      {clusterName}
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {keywords.map((kw, kIdx) => (
                        <span 
                          key={kIdx} 
                          className="inline-block px-2 py-0.5 bg-slate-50 dark:bg-slate-950 border border-slate-200/40 dark:border-slate-850 text-slate-500 dark:text-slate-400 text-xs font-medium rounded-md"
                        >
                          {kw}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Internal Linking Suggestions */}
          {post.observability?.internal_linking_suggestions && post.observability.internal_linking_suggestions.length > 0 && (
            <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/60 dark:border-slate-800/60 rounded-2xl p-6 shadow-sm backdrop-blur-md">
              <h3 className="font-bold text-xs text-slate-400 dark:text-slate-500 uppercase tracking-widest pb-3 mb-4 border-b border-slate-200/50 dark:border-slate-800/50">
                🔗 Link Recommendations
              </h3>
              
              <div className="space-y-3">
                <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">
                  Optimize Anchor Connections:
                </span>
                <div className="flex flex-col gap-2">
                  {post.observability.internal_linking_suggestions.map((slug, idx) => (
                    <code 
                      key={idx} 
                      className="px-2.5 py-1.5 bg-slate-50 dark:bg-slate-950 text-violet-600 dark:text-violet-450 text-xs font-semibold rounded-lg font-mono border border-slate-200/40 dark:border-slate-850 break-all"
                    >
                      {slug}
                    </code>
                  ))}
                </div>
              </div>
            </div>
          )}
        </aside>
      </main>
      <Footer />
    </div>
  );
}
