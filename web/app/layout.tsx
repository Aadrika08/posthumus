export const metadata = { title: "Letters to the Thousand" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ background: "#0a0a0a", color: "#e8e8e8", fontFamily: "Georgia, serif", margin: 0 }}>
        {children}
      </body>
    </html>
  );
}
