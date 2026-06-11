import React from "react";
import fs from "fs";
import path from "path";
import { notFound } from "next/navigation";
import PostClient from "@/components/PostClient";

interface PageProps {
  params: Promise<{
    slug: string;
  }>;
}

// Generate static routes at build time
export async function generateStaticParams() {
  const outputsDir = path.join(process.cwd(), "outputs");
  if (!fs.existsSync(outputsDir)) {
    return [];
  }

  const files = fs.readdirSync(outputsDir);
  return files
    .filter((file) => file.endsWith(".json"))
    .map((file) => ({
      slug: file.replace(".json", ""),
    }));
}

export default async function Page({ params }: PageProps) {
  const { slug } = await params;
  const filePath = path.join(process.cwd(), "outputs", `${slug}.json`);

  if (!fs.existsSync(filePath)) {
    notFound();
  }

  let post = null;
  try {
    const rawContent = fs.readFileSync(filePath, "utf-8");
    post = JSON.parse(rawContent);
  } catch (e) {
    console.error(`Error loading post JSON for ${slug}:`, e);
    notFound();
  }

  return <PostClient post={post} />;
}
