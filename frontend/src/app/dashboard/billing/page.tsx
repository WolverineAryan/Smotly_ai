'use client';

import React from 'react';
import DashboardLayout from '@/components/layout/DashboardLayout';
import { CheckIcon, XMarkIcon } from '@heroicons/react/24/outline';
import { cn } from '@/lib/utils';
import toast from 'react-hot-toast';
import { useAuthStore } from '@/store/authStore';

const plans = [
  {
    name: 'Free',
    price: '$0',
    period: '/month',
    description: 'For individuals getting started',
    features: [
      { name: '3 projects', included: true },
      { name: '10 AI generations/month', included: true },
      { name: '5 templates', included: true },
      { name: 'PDF downloads', included: true },
      { name: 'Basic support', included: true },
      { name: 'Custom templates', included: false },
      { name: 'API access', included: false },
      { name: 'Priority support', included: false },
    ],
    cta: 'Current Plan',
    popular: false,
    color: 'border-gray-200',
  },
  {
    name: 'Pro',
    price: '$19',
    period: '/month',
    description: 'For professionals and researchers',
    features: [
      { name: 'Unlimited projects', included: true },
      { name: '500 AI generations/month', included: true },
      { name: 'All templates', included: true },
      { name: 'Priority compilation', included: true },
      { name: 'Priority support', included: true },
      { name: 'Custom templates', included: true },
      { name: 'API access', included: true },
      { name: 'Team collaboration', included: false },
    ],
    cta: 'Upgrade to Pro',
    popular: true,
    color: 'border-primary-500',
  },
  {
    name: 'Enterprise',
    price: '$99',
    period: '/month',
    description: 'For teams and organizations',
    features: [
      { name: 'Unlimited everything', included: true },
      { name: 'Unlimited AI generations', included: true },
      { name: 'All templates + custom', included: true },
      { name: 'Priority compilation', included: true },
      { name: '24/7 dedicated support', included: true },
      { name: 'Custom templates', included: true },
      { name: 'API access', included: true },
      { name: 'Team collaboration', included: true },
    ],
    cta: 'Contact Sales',
    popular: false,
    color: 'border-accent-500',
  },
];

export default function BillingPage() {
  const { user } = useAuthStore();
  const currentPlan = user?.tier || 'free';

  const handleUpgrade = (planName: string) => {
    toast.success(`Upgrade request for ${planName} plan submitted! We'll contact you shortly.`);
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Billing & Plans</h2>
          <p className="mt-1 text-sm text-gray-500">Manage your subscription and billing</p>
        </div>

        {/* Current Plan Banner */}
        <div className="bg-gradient-to-r from-primary-600 to-accent-600 rounded-2xl p-8 text-white">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-primary-100 text-sm">Current Plan</p>
              <h3 className="text-2xl font-bold mt-1 capitalize">{currentPlan} Plan</h3>
              <p className="text-primary-100 mt-2">
                {currentPlan === 'free' ? 'Upgrade to unlock more features' : 'You have full access to premium features'}
              </p>
            </div>
            {currentPlan === 'free' && (
              <button onClick={() => handleUpgrade('Pro')} className="px-6 py-2.5 bg-white text-primary-600 rounded-lg font-medium text-sm hover:bg-primary-50 transition-colors">
                Upgrade Now
              </button>
            )}
          </div>
        </div>

        {/* Plans Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {plans.map((plan) => (
            <div
              key={plan.name}
              className={cn(
                "relative bg-white rounded-2xl border-2 p-8",
                plan.color,
                plan.popular && "shadow-xl scale-105",
                currentPlan === plan.name.toLowerCase() && "ring-2 ring-primary-500"
              )}
            >
              {plan.popular && (
                <div className="absolute -top-4 left-1/2 -translate-x-1/2 bg-primary-500 text-white px-4 py-1 rounded-full text-sm font-medium">
                  Most Popular
                </div>
              )}
              {currentPlan === plan.name.toLowerCase() && (
                <div className="absolute -top-4 right-4 bg-success-500 text-white px-3 py-1 rounded-full text-xs font-medium">
                  Active
                </div>
              )}

              <div className="text-center">
                <h3 className="text-lg font-semibold text-gray-900">{plan.name}</h3>
                <div className="mt-4 flex items-baseline justify-center">
                  <span className="text-4xl font-bold text-gray-900">{plan.price}</span>
                  <span className="ml-1 text-gray-500">{plan.period}</span>
                </div>
                <p className="mt-2 text-sm text-gray-500">{plan.description}</p>
              </div>

              <ul className="mt-8 space-y-4">
                {plan.features.map((feature) => (
                  <li key={feature.name} className="flex items-center">
                    {feature.included ? (
                      <CheckIcon className="w-5 h-5 text-success-500 shrink-0" />
                    ) : (
                      <XMarkIcon className="w-5 h-5 text-gray-300 shrink-0" />
                    )}
                    <span className={cn("ml-3 text-sm", feature.included ? "text-gray-700" : "text-gray-400")}>
                      {feature.name}
                    </span>
                  </li>
                ))}
              </ul>

              <button
                onClick={() => handleUpgrade(plan.name)}
                disabled={currentPlan === plan.name.toLowerCase()}
                className={cn(
                  "mt-8 w-full py-3 rounded-xl text-sm font-medium transition-all",
                  currentPlan === plan.name.toLowerCase()
                    ? "bg-gray-100 text-gray-400 cursor-not-allowed"
                    : plan.popular
                      ? "bg-primary-600 text-white hover:bg-primary-700 shadow-lg"
                      : "bg-gray-900 text-white hover:bg-gray-800"
                )}
              >
                {currentPlan === plan.name.toLowerCase() ? 'Current Plan' : plan.cta}
              </button>
            </div>
          ))}
        </div>

        {/* Usage Info */}
        <div className="bg-white rounded-xl border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Usage This Month</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[
              { label: 'Projects', value: '0/3', progress: 0 },
              { label: 'Generations', value: '0/10', progress: 0 },
              { label: 'Storage', value: '0 MB / 100 MB', progress: 0 },
            ].map((item) => (
              <div key={item.label} className="p-4 bg-gray-50 rounded-lg">
                <div className="flex justify-between mb-2">
                  <span className="text-sm text-gray-600">{item.label}</span>
                  <span className="text-sm font-medium text-gray-900">{item.value}</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div className="bg-primary-500 h-2 rounded-full transition-all" style={{ width: `${item.progress}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Contact */}
        <div className="text-center py-8">
          <p className="text-sm text-gray-500">
            Need a custom plan? {' '}
            <button onClick={() => toast.success('Our team will contact you soon!')} className="text-primary-600 font-medium hover:text-primary-700">
              Contact our sales team
            </button>
          </p>
        </div>
      </div>
    </DashboardLayout>
  );
}