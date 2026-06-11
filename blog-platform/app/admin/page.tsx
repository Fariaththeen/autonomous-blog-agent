import React from "react";
import AdminClient from "@/components/AdminClient";

export const revalidate = 0; // Disable static compilation caching so queue is always fresh

export default function Page() {
  return <AdminClient />;
}
