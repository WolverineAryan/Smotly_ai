'use client';

import React from 'react';
import { Toaster } from 'react-hot-toast';
import AuthInitializer from '@/components/auth/AuthInitializer';

export default function Providers({ children }: { children: React.ReactNode }) {
  return (
    <>
      <AuthInitializer />
      {children}
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: {
            background: '#363636',
            color: '#fff',
            fontSize: '14px',
            borderRadius: '12px',
          },
        }}
      />
    </>
  );
}