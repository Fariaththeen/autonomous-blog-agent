"use client";

import React, { useState, useEffect } from "react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import BlogCard from "./BlogCard";

interface Post {
  title: string;
  slug: string;
  category: string;
  featured_image: string | null;
  meta_description: string;
}

interface HomeClientProps {
  initialPosts: Post[];
}

export default function HomeClient({ initialPosts }: HomeClientProps) {
  const [theme, setTheme] = useState<string>("light");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [selectedCategory, setSelectedCategory] = useState<string>("All");

  useEffect(() => {
    const savedTheme = localStorage.getItem("theme");
    if (savedTheme) {
      setTheme(savedTheme);
      document.documentElement.classList.toggle("dark", savedTheme === "dark");
    } else if (window.matchMedia("(prefers-color-scheme: dark)").matches) {
      setTheme("dark");
      document.documentElement.classList.add("dark");
    }
  }, []);

  const toggleTheme = () => {
    const nextTheme = theme === "dark" ? "light" : "dark";
    setTheme(nextTheme);
    localStorage.setItem("theme", nextTheme);
    document.documentElement.classList.toggle("dark", nextTheme === "dark");
  };

  // Get list of unique categories
  const categoriesList = ["All", ...Array.from(new Set(initialPosts.map((p) => p.category)))];

  // Filter posts based on search input and category selection
  const filteredPosts = initialPosts.filter((post) => {
    const matchesSearch =
      !searchQuery ||
      post.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      post.category.toLowerCase().includes(searchQuery.toLowerCase()) ||
      post.meta_description.toLowerCase().includes(searchQuery.toLowerCase());
      
    const matchesCategory = selectedCategory === "All" || post.category === selectedCategory;
    
    return matchesSearch && matchesCategory;
  });

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors duration-300 relative overflow-x-hidden">
      {/* Decorative Glowing Mesh Layer */}
      <div className="mesh-bg"></div>
      <div className="figma-bg-band"></div>

      <Navbar theme={theme} toggleTheme={toggleTheme} />
      
      {/* Hero Section */}
      <section className="relative py-20 px-6">
        <div className="max-w-5xl mx-auto text-center relative z-10 space-y-6">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-violet-50 dark:bg-violet-950/40 text-violet-600 dark:text-violet-400 text-xs font-semibold rounded-full border border-violet-100 dark:border-violet-900/30">
            Our blog
          </span>
          
          <h1 className="font-extrabold text-4xl sm:text-5xl md:text-6xl tracking-tight max-w-4xl mx-auto leading-tight font-Outfit text-slate-900 dark:text-white">
            Resources and insights
          </h1>
          
          <p className="mt-4 text-base sm:text-lg max-w-2xl mx-auto text-slate-500 dark:text-slate-400 font-light leading-relaxed">
            The latest industry news, interviews, technologies, and resources.
          </p>
          
          {/* Refined Search Box */}
          <div className="mt-8 max-w-md mx-auto relative group">
            <div className="relative">
              <input
                type="text"
                placeholder="Search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-11 pr-4 py-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800/80 text-slate-855 dark:text-slate-100 placeholder-slate-400 dark:placeholder-slate-500 focus:border-violet-500/50 dark:focus:border-violet-450/50 outline-none shadow-sm focus:shadow-md transition-all duration-300 text-sm"
              />
              <svg className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 dark:text-slate-500 pointer-events-none" fill="none" stroke="currentColor" strokeWidth="2.5" viewBox="0 0 24 24">
                <path d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
              </svg>
            </div>
          </div>
        </div>
      </section>

      {/* Stats Counter Section (Glassmorphic Metrics) */}
      <section className="max-w-6xl mx-auto w-full px-6 grid grid-cols-1 sm:grid-cols-3 gap-6 relative z-20 pb-8">
        <div className="bg-white/60 dark:bg-slate-900/40 border border-violet-100/40 dark:border-violet-900/20 backdrop-blur-md p-6 rounded-2xl text-center flex flex-col items-center">
          <div className="w-9 h-9 rounded-xl bg-violet-50 dark:bg-violet-950/45 border border-violet-100 dark:border-violet-900/30 flex items-center justify-center text-violet-500 dark:text-violet-400 mb-3">
            📚
          </div>
          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white font-Outfit">
            {initialPosts.length}
          </h2>
          <p className="mt-1 text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest">
            Articles Published
          </p>
        </div>
        
        <div className="bg-white/60 dark:bg-slate-900/40 border border-violet-100/40 dark:border-violet-900/20 backdrop-blur-md p-6 rounded-2xl text-center flex flex-col items-center">
          <div className="w-9 h-9 rounded-xl bg-violet-50 dark:bg-violet-950/45 border border-violet-100 dark:border-violet-900/30 flex items-center justify-center text-violet-500 dark:text-violet-400 mb-3">
            🏷️
          </div>
          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white font-Outfit">
            {categoriesList.length - 1}
          </h2>
          <p className="mt-1 text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest">
            Active Topics
          </p>
        </div>
        
        <div className="bg-white/60 dark:bg-slate-900/40 border border-violet-100/40 dark:border-violet-900/20 backdrop-blur-md p-6 rounded-2xl text-center flex flex-col items-center">
          <div className="w-9 h-9 rounded-xl bg-violet-50 dark:bg-violet-950/45 border border-violet-100 dark:border-violet-900/30 flex items-center justify-center text-violet-500 dark:text-violet-400 mb-3">
            🔥
          </div>
          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white font-Outfit">
            100%
          </h2>
          <p className="mt-1 text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest">
            AI Self-Audited
          </p>
        </div>
      </section>

      {/* Main Grid Content */}
      <main className="max-w-6xl mx-auto w-full px-6 py-8 flex-grow space-y-8 relative z-20">
        
        {/* Category Filters Row */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200/50 dark:border-slate-800/50 pb-5">
          <h2 className="text-lg font-bold font-Outfit flex items-center gap-3 text-slate-800 dark:text-slate-200">
            Latest Insights
            <span className="text-[10px] font-bold px-2 py-0.5 bg-violet-50 dark:bg-violet-950 text-violet-600 dark:text-violet-400 rounded-lg border border-violet-100/30 dark:border-violet-900/30">
              {filteredPosts.length}
            </span>
          </h2>
          
          {/* Scrollable Pills container */}
          <div className="flex items-center gap-2 overflow-x-auto pb-2 sm:pb-0 scrollbar-none">
            {categoriesList.map((category) => (
              <button
                key={category}
                onClick={() => setSelectedCategory(category)}
                className={`px-3 py-1 rounded-lg text-xs font-bold border whitespace-nowrap cursor-pointer transition-all duration-200 ${
                  selectedCategory === category
                    ? "bg-violet-50 border-violet-200 text-violet-750 dark:bg-violet-955 dark:border-violet-900/40 dark:text-violet-400 shadow-sm"
                    : "bg-white dark:bg-slate-900 border-slate-200/80 dark:border-slate-800/80 text-slate-500 hover:text-slate-850 dark:text-slate-400 dark:hover:text-slate-200 hover:border-slate-350 dark:hover:border-slate-700"
                }`}
              >
                {category}
              </button>
            ))}
          </div>
        </div>
        
        {filteredPosts.length === 0 ? (
          <div className="flex flex-col items-center justify-center text-center py-24 bg-white/40 dark:bg-slate-900/20 rounded-2xl border border-slate-200/50 dark:border-slate-800/50 backdrop-blur-sm">
            <svg className="w-12 h-12 text-slate-300 dark:text-slate-700 stroke-current mb-4" fill="none" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
            </svg>
            <h3 className="text-base font-bold text-slate-400 dark:text-slate-500">No matching articles found.</h3>
          </div>
        ) : (
          <div className="space-y-12">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
              {filteredPosts.map((post) => (
                <BlogCard key={post.slug} {...post} />
              ))}
            </div>
            
            {/* Load More Button */}
            <div className="flex justify-center pt-4">
              <button className="px-6 py-2.5 bg-violet-50 hover:bg-violet-100/80 dark:bg-violet-950/30 dark:hover:bg-violet-900/30 border border-violet-100/80 dark:border-violet-900/40 text-violet-700 dark:text-violet-400 text-xs font-bold rounded-full cursor-pointer hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 flex items-center gap-2 shadow-sm">
                <span>↓</span> Load more
              </button>
            </div>
          </div>
        )}
      </main>

      <Footer />
    </div>
  );
}
