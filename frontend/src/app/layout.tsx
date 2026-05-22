import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import Providers from '@/components/layout/Providers';

const inter = Inter({ 
  subsets: ['latin'],
  variable: '--font-inter',
});

export const metadata: Metadata = {
  title: 'Smotly.ai - AI-Powered LaTeX Report Generator',
  description: 'Generate professional LaTeX reports and academic papers with AI',
  keywords: ['LaTeX', 'AI', 'report generator', 'academic papers', 'document generation'],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="h-full">
      <body className={`${inter.variable} font-sans h-full antialiased`}>
        <Providers>
          {children}
        </Providers>
      </body>
    </html>
  );
}