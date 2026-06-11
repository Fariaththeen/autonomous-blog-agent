import React from "react";
import fs from "fs";
import path from "path";
import HomeClient from "@/components/HomeClient";

interface Post {
  title: string;
  slug: string;
  category: string;
  featured_image: string | null;
  meta_description: string;
}

export const revalidate = 0; // Disable caching so dynamic files are picked up

export default async function Page() {
  const outputsDir = path.join(process.cwd(), "outputs");
  const posts: Post[] = [];

  if (fs.existsSync(outputsDir)) {
    const files = fs.readdirSync(outputsDir);
    
    for (const file of files) {
      if (file.endsWith(".json")) {
        try {
          const filePath = path.join(outputsDir, file);
          const rawContent = fs.readFileSync(filePath, "utf-8");
          const parsed = JSON.parse(rawContent);
          
          posts.push({
            title: parsed.title || "Untitled",
            slug: parsed.slug || file.replace(".json", ""),
            category: parsed.category || "General",
            featured_image: parsed.featured_image || null,
            meta_description: parsed.meta_description || "",
          });
        } catch (e) {
          console.error(`Error reading or parsing ${file}:`, e);
        }
      }
    }
  }

  // Reverse posts list so the newest articles (which have newer file names/dates) appear first
  posts.reverse();

  return <HomeClient initialPosts={posts} />;
}
