'use client';

import React, { useState } from 'react';
import DashboardLayout from '@/components/layout/DashboardLayout';
import {
  BookOpenIcon,
  ChatBubbleLeftRightIcon,
  VideoCameraIcon,
  QuestionMarkCircleIcon,
  EnvelopeIcon,
  MagnifyingGlassIcon,
  ChevronRightIcon,
} from '@heroicons/react/24/outline';
import toast from 'react-hot-toast';

const faqs = [
  {
    question: 'How do I create a new project?',
    answer: 'Click on "New Project" from the dashboard or projects page. Give it a name and optional description, then start adding resources and generating LaTeX.',
  },
  {
    question: 'How does AI generation work?',
    answer: 'Enter a prompt describing what you want, and our AI will generate properly formatted LaTeX code. You can download the .tex file or preview it in your browser.',
  },
  {
    question: 'What templates are available?',
    answer: 'We offer IEEE, APA, ACM, Corporate Report, Thesis, and more. Visit the Templates page to see all available templates.',
  },
  {
    question: 'How do I download my documents?',
    answer: 'Go to your project, click on the History tab, and click "Download .tex file" on any generation. You can compile the .tex file locally.',
  },
];

export default function HelpPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [openFaq, setOpenFaq] = useState<number | null>(null);
  const [message, setMessage] = useState('');

  const filteredFaqs = faqs.filter(faq =>
    faq.question.toLowerCase().includes(searchQuery.toLowerCase()) ||
    faq.answer.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleSubmitTicket = () => {
    if (!message.trim()) {
      toast.error('Please describe your issue');
      return;
    }
    toast.success('Support ticket submitted! We\'ll reply within 24 hours.');
    setMessage('');
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Help & Support</h2>
          <p className="mt-1 text-sm text-gray-500">Get help with Smotly.ai</p>
        </div>

        {/* Search */}
        <div className="bg-white rounded-xl border border-gray-200 p-6">
          <div className="max-w-2xl mx-auto">
            <div className="relative">
              <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input
                type="text"
                placeholder="Search for help..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
              />
            </div>
          </div>
        </div>

        {/* Quick Links */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            { title: 'Getting Started Guide', description: 'Learn the basics', icon: BookOpenIcon },
            { title: 'Video Tutorials', description: 'Watch step-by-step guides', icon: VideoCameraIcon },
            { title: 'Contact Support', description: 'Get help from our team', icon: ChatBubbleLeftRightIcon },
          ].map((link) => (
            <button key={link.title} onClick={() => toast.success('Coming soon!')} className="bg-white rounded-xl border border-gray-200 p-6 text-left hover:shadow-md hover:border-primary-200 transition-all group">
              <link.icon className="w-8 h-8 text-primary-500 mb-3 group-hover:scale-110 transition-transform" />
              <h4 className="text-sm font-semibold text-gray-900">{link.title}</h4>
              <p className="text-xs text-gray-500 mt-1">{link.description}</p>
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* FAQs */}
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              <QuestionMarkCircleIcon className="w-5 h-5 mr-2 text-primary-500" />
              Frequently Asked Questions
            </h3>
            <div className="space-y-3">
              {filteredFaqs.map((faq, index) => (
                <div key={index} className="border border-gray-200 rounded-lg">
                  <button onClick={() => setOpenFaq(openFaq === index ? null : index)} className="w-full flex items-center justify-between p-4 text-left hover:bg-gray-50 transition-colors">
                    <span className="text-sm font-medium text-gray-900">{faq.question}</span>
                    <ChevronRightIcon className={`w-5 h-5 text-gray-400 transition-transform ${openFaq === index ? 'rotate-90' : ''}`} />
                  </button>
                  {openFaq === index && (
                    <div className="px-4 pb-4">
                      <p className="text-sm text-gray-600">{faq.answer}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Contact */}
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              <EnvelopeIcon className="w-5 h-5 mr-2 text-primary-500" />
              Contact Support
            </h3>
            <div className="space-y-4">
              <div className="flex items-center space-x-3 p-3 bg-gray-50 rounded-lg">
                <ChatBubbleLeftRightIcon className="w-5 h-5 text-primary-500" />
                <div>
                  <p className="text-sm font-medium text-gray-900">Live Chat</p>
                  <p className="text-xs text-gray-500">Available for Pro users</p>
                </div>
              </div>
              <div className="flex items-center space-x-3 p-3 bg-gray-50 rounded-lg">
                <EnvelopeIcon className="w-5 h-5 text-primary-500" />
                <div>
                  <p className="text-sm font-medium text-gray-900">Email</p>
                  <p className="text-xs text-gray-500">support@smotly.ai</p>
                </div>
              </div>
            </div>

            <div className="mt-6">
              <label className="block text-sm font-medium text-gray-700 mb-2">Send us a message</label>
              <textarea
                rows={4}
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Describe your issue..."
                className="w-full px-3 py-2.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 resize-none"
              />
              <button onClick={handleSubmitTicket} className="mt-3 w-full py-2.5 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 transition-colors">
                Submit Ticket
              </button>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}