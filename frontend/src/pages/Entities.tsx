import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Users,
  Search,
  Plus,
  ShieldCheck,
  CreditCard,
  Smartphone,
  CheckCircle,
  AlertTriangle,
  UserCheck,
  X,
  ExternalLink,
  Share2,
} from 'lucide-react';
import { entityService } from '../services/api/entity.service';
import { Customer, Account, Device } from '../types';
import { Badge } from '../components/shared/Badge';
import { LoadingSpinner } from '../components/shared/LoadingSpinner';
import { ErrorBanner } from '../components/shared/ErrorBanner';

export const Entities: React.FC = () => {
  const navigate = useNavigate();
  const [customerList, setCustomerList] = useState<Customer[]>([]);
  const [accountList, setAccountList] = useState<Account[]>([]);
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState<string>('');

  // Quick Customer Creation Modal
  const [showCreateModal, setShowCreateModal] = useState<boolean>(false);
  const [newExtId, setNewExtId] = useState<string>('CUST-883921');
  const [newFirstName, setNewFirstName] = useState<string>('Alex');
  const [newLastName, setNewLastName] = useState<string>('Vance');
  const [newEmail, setNewEmail] = useState<string>('alex.vance@blackmesa.org');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  const fetchEntities = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [customers, accounts] = await Promise.all([
        entityService.listCustomers(),
        entityService.listAccounts(),
      ]);
      setCustomerList(customers);
      setAccountList(accounts);
      if (customers.length > 0 && !customer) {
        const firstCust = customers[0];
        const linkedAccounts = accounts.filter((a) => a.customer_id === firstCust.id);
        setCustomer({
          ...firstCust,
          accounts: linkedAccounts,
        });
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load entities directory.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchEntities();
  }, []);

  const handleSelectCustomer = (selected: Customer) => {
    const linkedAccounts = accountList.filter((a) => a.customer_id === selected.id);
    setCustomer({
      ...selected,
      accounts: linkedAccounts,
    });
  };

  const handleCreateCustomer = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const created = await entityService.createCustomer({
        external_customer_id: newExtId.trim(),
        first_name: newFirstName.trim(),
        last_name: newLastName.trim(),
        email: newEmail.trim(),
        kyc_status: 'VERIFIED',
      });
      setShowCreateModal(false);
      await fetchEntities();
      setCustomer(created);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Customer registration failed.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const filteredCustomers = customerList.filter((c) => {
    if (!searchTerm) return true;
    const term = searchTerm.toLowerCase();
    return (
      c.first_name.toLowerCase().includes(term) ||
      c.last_name.toLowerCase().includes(term) ||
      c.email.toLowerCase().includes(term) ||
      c.external_customer_id.toLowerCase().includes(term) ||
      c.id.toLowerCase().includes(term)
    );
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#111914] p-4 rounded-xl border border-[#26352D] card-glow">
        <div>
          <h2 className="text-sm font-bold font-heading text-[#E8F0EA] tracking-wide uppercase flex items-center space-x-2">
            <Users className="w-4 h-4 text-[#55E6A5]" />
            <span>Customer & Account Intelligence</span>
          </h2>
          <p className="text-xs text-[#82968B] mt-0.5">
            Cross-entity KYC verification, device link analysis, and account balances.
          </p>
        </div>

        <div className="flex items-center space-x-3 text-xs font-mono">
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#55E6A5] hover:bg-[#55E6A5]/90 text-black font-semibold font-heading transition shadow-[0_0_15px_-3px_rgba(85,230,165,0.4)]"
          >
            <Plus className="w-4 h-4 text-black" />
            <span>Register Customer</span>
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} />}

      {/* Customer Directory Table */}
      <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <h3 className="text-xs font-bold font-heading text-[#E8F0EA] uppercase tracking-wider flex items-center space-x-2">
            <UserCheck className="w-4 h-4 text-[#55E6A5]" />
            <span>Verified Customer Directory ({filteredCustomers.length})</span>
          </h3>

          <div className="relative w-full sm:w-64">
            <Search className="w-3.5 h-3.5 text-[#82968B] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search customers..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 bg-[#080B09] border border-[#26352D] rounded-lg text-xs font-mono text-[#E8F0EA] placeholder-[#82968B] focus:outline-none focus:border-[#55E6A5]"
            />
          </div>
        </div>

        {isLoading ? (
          <div className="flex justify-center py-8">
            <LoadingSpinner size="md" />
          </div>
        ) : filteredCustomers.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="text-[10px] uppercase text-[#82968B] bg-[#080B09] border-b border-[#26352D]">
                <tr>
                  <th className="py-2.5 px-3">Customer Name</th>
                  <th className="py-2.5 px-3">External ID</th>
                  <th className="py-2.5 px-3">Email</th>
                  <th className="py-2.5 px-3">KYC Status</th>
                  <th className="py-2.5 px-3">Linked Accounts</th>
                  <th className="py-2.5 px-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#26352D]/60">
                {filteredCustomers.map((c) => {
                  const numAccs = accountList.filter((a) => a.customer_id === c.id).length;
                  const isSelected = customer?.id === c.id;
                  return (
                    <tr
                      key={c.id}
                      onClick={() => handleSelectCustomer(c)}
                      className={`cursor-pointer transition ${isSelected ? 'bg-[#17211A] border-l-2 border-[#55E6A5]' : 'hover:bg-[#17211A]/50'
                        }`}
                    >
                      <td className="py-2.5 px-3 font-semibold text-[#E8F0EA]">
                        {c.first_name} {c.last_name}
                      </td>
                      <td className="py-2.5 px-3 text-[#55E6A5] font-mono">{c.external_customer_id}</td>
                      <td className="py-2.5 px-3 text-[#82968B]">{c.email}</td>
                      <td className="py-2.5 px-3">
                        <Badge value={c.kyc_status} size="sm" />
                      </td>
                      <td className="py-2.5 px-3 text-[#E8F0EA] font-mono">{numAccs} accounts</td>
                      <td className="py-2.5 px-3 text-right">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleSelectCustomer(c);
                          }}
                          className="px-2 py-1 rounded bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] text-[11px] font-mono border border-[#26352D]"
                        >
                          Select 360° Profile
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-xs text-[#82968B] font-mono text-center py-6">
            No customers match the current filter.
          </p>
        )}
      </div>

      {/* Selected Customer 360° Profile & Accounts */}
      {customer && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow space-y-3">
            <div className="flex items-center justify-between pb-3 border-b border-[#26352D]">
              <span className="text-xs font-bold font-heading text-[#E8F0EA] uppercase">
                Customer Profile
              </span>
              <Badge value={customer.kyc_status} size="sm" />
            </div>

            <div className="space-y-2 text-xs font-mono">
              <div>
                <span className="text-[10px] text-[#82968B] block">NAME</span>
                <span className="text-sm font-bold text-[#E8F0EA]">{customer.first_name} {customer.last_name}</span>
              </div>
              <div>
                <span className="text-[10px] text-[#82968B] block">CUSTOMER ID</span>
                <span className="text-[#55E6A5]">{customer.external_customer_id}</span>
              </div>
              <div>
                <span className="text-[10px] text-[#82968B] block">EMAIL</span>
                <span className="text-[#E8F0EA]">{customer.email}</span>
              </div>
            </div>

            <div className="pt-2 border-t border-[#26352D]">
              <button
                onClick={() => navigate(`/graph?entity=CUSTOMER&id=${customer.id}`)}
                className="w-full py-2 px-3 rounded-lg bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] border border-[#26352D] text-xs font-mono transition flex items-center justify-center space-x-2"
              >
                <Share2 className="w-3.5 h-3.5" />
                <span>Explore in Graph Intelligence</span>
              </button>
            </div>
          </div>

          <div className="md:col-span-2 bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow space-y-3">
            <div className="flex items-center justify-between pb-3 border-b border-[#26352D]">
              <span className="text-xs font-bold font-heading text-[#E8F0EA] uppercase">
                Linked Monetary Accounts ({customer.accounts?.length ?? 0})
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs font-mono">
              {customer.accounts && customer.accounts.length > 0 ? (
                customer.accounts.map((acc) => (
                  <div key={acc.id} className="p-3.5 rounded-lg bg-[#17211A] border border-[#26352D] space-y-1">
                    <div className="flex justify-between items-center">
                      <span className="text-[#55E6A5] font-bold">{acc.account_number}</span>
                      <Badge value={acc.status} size="sm" />
                    </div>
                    <div className="flex justify-between text-[#82968B] text-[11px] pt-1">
                      <span>{acc.account_type}</span>
                      <span className="text-[#E8F0EA] font-semibold">${Number(acc.balance).toLocaleString()}</span>
                    </div>
                    <div className="pt-2 flex justify-end">
                      <button
                        onClick={() => navigate(`/graph?entity=ACCOUNT&id=${acc.id}`)}
                        className="text-[10px] text-[#55E6A5] hover:underline flex items-center space-x-1"
                      >
                        <span>Trace Account</span>
                        <ExternalLink className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-xs text-[#82968B] col-span-2 py-4 text-center">
                  No accounts linked to this customer profile.
                </p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Quick Customer Registration Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/85 backdrop-blur-sm">
          <div className="w-full max-w-md bg-[#0D120F] border border-[#26352D] rounded-xl p-6 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-[#26352D]">
              <h3 className="text-sm font-bold font-heading text-[#E8F0EA] uppercase flex items-center space-x-2">
                <Plus className="w-4 h-4 text-[#55E6A5]" />
                <span>Register Verified Customer</span>
              </h3>
              <button onClick={() => setShowCreateModal(false)} className="text-[#82968B] hover:text-[#E8F0EA]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateCustomer} className="mt-4 space-y-3 text-xs font-mono">
              <div>
                <label className="text-[#82968B] block mb-1">EXTERNAL CUSTOMER ID</label>
                <input
                  type="text"
                  required
                  value={newExtId}
                  onChange={(e) => setNewExtId(e.target.value)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-[#82968B] block mb-1">FIRST NAME</label>
                  <input
                    type="text"
                    required
                    value={newFirstName}
                    onChange={(e) => setNewFirstName(e.target.value)}
                    className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                  />
                </div>
                <div>
                  <label className="text-[#82968B] block mb-1">LAST NAME</label>
                  <input
                    type="text"
                    required
                    value={newLastName}
                    onChange={(e) => setNewLastName(e.target.value)}
                    className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                  />
                </div>
              </div>

              <div>
                <label className="text-[#82968B] block mb-1">EMAIL ADDRESS</label>
                <input
                  type="email"
                  required
                  value={newEmail}
                  onChange={(e) => setNewEmail(e.target.value)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                />
              </div>

              <div className="pt-2 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3 py-2 rounded-lg bg-[#17211A] text-[#82968B] hover:text-[#E8F0EA] border border-[#26352D]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="px-4 py-2 rounded-lg bg-[#55E6A5] text-black font-semibold font-heading hover:bg-[#55E6A5]/90 transition disabled:opacity-50"
                >
                  {isSubmitting ? 'Registering...' : 'Provision Customer'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
