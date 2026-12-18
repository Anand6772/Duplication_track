import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Duplication Track",
  description: "Multilingual detection of engagement names to delete",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
