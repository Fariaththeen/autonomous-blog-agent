import React from "react";
import Link from "next/link";

interface BlogCardProps {
  title: string;
  slug: string;
  category: string;
  featured_image: string | null;
  meta_description: string;
}


export default function BlogCard({
  title,
  slug,
  category,
  featured_image,
  meta_description,
}: BlogCardProps) {
  const imageUrl = featured_image ? `/images/${featured_image}` : null;
  
  // Hashed mock author function for premium visuals matching the Figma design
  const getMockAuthor = (s: string) => {
    const hash = s.split("").reduce((acc, char) => acc + char.charCodeAt(0), 0);
    const authors = [
      { name: "Olivia Rhye", avatar: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=80&h=80&q=80" },
      { name: "Phoenix Baker", avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=80&h=80&q=80" },
      { name: "Lana Steiner", avatar: "https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=80&h=80&q=80" },
      { name: "Demi Wilkinson", avatar: "https://images.unsplash.com/photo-1438761681033-6461ffad8d80?auto=format&fit=crop&w=80&h=80&q=80" },
      { name: "Alec Whitten", avatar: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=80&h=80&q=80" },
    ];
    const dates = ["20 Jun 2026", "19 Jun 2026", "18 Jun 2026", "17 Jun 2026", "16 Jun 2026"];
    return {
      author: authors[hash % authors.length],
      date: dates[hash % dates.length]
    };
  };

  const { author, date } = getMockAuthor(slug);

  return (
    <Link href={`/blog/${slug}`} className="group block flex flex-col bg-white dark:bg-slate-900 border border-slate-100 dark:border-slate-800/50 rounded-xl overflow-hidden shadow-[0_4px_20px_rgba(0,0,0,0.02)] hover:shadow-[0_12px_32px_rgba(139,92,246,0.04)] hover:border-violet-500/20 transition-all duration-300 flex-grow cursor-pointer">
      <article className="flex flex-col h-full">
        {/* Visual Header */}
        <div className="relative w-full h-52 overflow-hidden bg-slate-50 dark:bg-slate-950/80">
          {imageUrl ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={imageUrl}
              alt={title}
              className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-[1.02]"
            />
          ) : (
            <div className="w-full h-full bg-gradient-to-br from-violet-500/5 to-purple-500/5 flex items-center justify-center">
              <span className="text-3xl text-violet-500/20 dark:text-violet-400/20">📝</span>
            </div>
          )}
        </div>
        
        {/* Content Details */}
        <div className="flex flex-col flex-grow p-6 space-y-3">
          <span className="text-xs font-semibold text-violet-650 dark:text-violet-400 tracking-wide uppercase">
            {category}
          </span>
          
          <div className="flex items-start justify-between gap-2 group/title">
            <h3 className="font-bold text-lg leading-snug text-slate-900 dark:text-white group-hover:text-violet-600 dark:group-hover:text-violet-400 transition-colors duration-200 font-Outfit line-clamp-2">
              {title}
            </h3>
            <span className="text-slate-400 group-hover:text-violet-600 dark:group-hover:text-violet-400 transition-colors duration-200 text-lg leading-none pt-0.5 select-none">
              ↗
            </span>
          </div>
          
          <p className="text-slate-500 dark:text-slate-400 text-sm leading-relaxed line-clamp-3 font-light flex-grow">
            {meta_description}
          </p>
          
          {/* Author Meta Row */}
          <div className="flex items-center gap-3 pt-4 border-t border-slate-100 dark:border-slate-800/60">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={author.avatar}
              alt={author.name}
              className="w-8 h-8 rounded-full object-cover border border-slate-200/50 dark:border-slate-800"
            />
            <div className="flex flex-col text-xs">
              <span className="font-bold text-slate-850 dark:text-slate-200">{author.name}</span>
              <span className="text-slate-400 dark:text-slate-500">{date}</span>
            </div>
          </div>
        </div>
      </article>
    </Link>
  );
}
