import "./globals.css";

export const metadata = {
  title: "Support AI Workbench",
  description: "Human-in-the-loop workbench for support tickets and feedback."
};

export default function RootLayout({
  children
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
