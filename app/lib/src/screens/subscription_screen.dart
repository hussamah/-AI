import 'dart:async';
import 'dart:io' show Platform;

import 'package:in_app_purchase/in_app_purchase.dart';
import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../l10n/app_localizations.dart';
import '../config.dart';
import '../state/app_state.dart';
import 'common.dart';

/// Trial and subscription status. Purchases go through the platform store only, and the
/// server verifies every purchase before granting access. The client cannot change entitlements.
class SubscriptionScreen extends StatefulWidget {
  const SubscriptionScreen({super.key});

  @override
  State<SubscriptionScreen> createState() => _SubscriptionScreenState();
}

class _SubscriptionScreenState extends State<SubscriptionScreen> {
  StreamSubscription<List<PurchaseDetails>>? _purchases;
  List<ProductDetails> _products = const [];
  bool _storeAvailable = false;
  bool _busy = false;

  String? get _store {
    if (Platform.isAndroid) return 'google_play';
    if (Platform.isIOS) return 'app_store';
    if (Platform.isMacOS) return 'mac_app_store';
    return null; // Microsoft Store purchases need the Windows Store SDK (not in this build).
  }

  @override
  void initState() {
    super.initState();
    context.read<AppState>().refreshEntitlement();
    if (!context.read<AppState>().backend.isDemo && _store != null) {
      _initStore();
    }
  }

  Future<void> _initStore() async {
    final iap = InAppPurchase.instance;
    _purchases = iap.purchaseStream.listen(_onPurchases);
    final available = await iap.isAvailable();
    if (!available) return;
    final resp = await iap.queryProductDetails(
      AppConfig.subscriptionProductIds,
    );
    if (mounted) {
      setState(() {
        _storeAvailable = true;
        _products = resp.productDetails;
      });
    }
  }

  Future<void> _onPurchases(List<PurchaseDetails> list) async {
    final state = context.read<AppState>();
    for (final p in list) {
      if (p.status == PurchaseStatus.purchased ||
          p.status == PurchaseStatus.restored) {
        try {
          final token = _store == 'google_play'
              ? p.verificationData.serverVerificationData
              : (p.purchaseID ?? '');
          state.setEntitlement(
            await state.backend.verifyPurchase(
              store: _store!,
              productId: p.productID,
              token: token,
            ),
          );
        } catch (e) {
          if (mounted) showError(context, e);
        }
      }
      if (p.pendingCompletePurchase) {
        await InAppPurchase.instance.completePurchase(p);
      }
    }
  }

  @override
  void dispose() {
    _purchases?.cancel();
    super.dispose();
  }

  Future<void> _startTrial() async {
    final state = context.read<AppState>();
    setState(() => _busy = true);
    try {
      state.setEntitlement(await state.backend.startTrial());
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final ent = context.watch<AppState>().entitlement;
    final locale = Localizations.localeOf(context).toLanguageTag();

    return Constrained(
      maxWidth: 700,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: ent == null
                  ? const Center(child: CircularProgressIndicator())
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        if (ent.subscriptionActive) ...[
                          Row(
                            children: [
                              Icon(
                                Icons.verified,
                                color: theme.colorScheme.primary,
                              ),
                              const SizedBox(width: 8),
                              Text(
                                l10n.subscriptionActive,
                                style: theme.textTheme.titleLarge,
                              ),
                            ],
                          ),
                          if (ent.subscriptionExpiresAt != null)
                            Text(
                              l10n.subscriptionExpires(
                                DateFormat.yMMMd(
                                  locale,
                                ).format(ent.subscriptionExpiresAt!.toLocal()),
                              ),
                            ),
                        ] else ...[
                          Text(
                            ent.trialNumber == 0
                                ? l10n.trialNone
                                : l10n.trialStatus(
                                    ent.trialNumber,
                                    ent.trialsTotal,
                                  ),
                            key: const Key('trial-status'),
                            style: theme.textTheme.titleLarge,
                          ),
                          if (ent.trialActive && ent.trialDaysRemaining != null)
                            Text(
                              l10n.trialRemaining(
                                ent.trialDaysRemaining!.toStringAsFixed(1),
                              ),
                            ),
                          if (!ent.trialActive && !ent.trialsLeft)
                            Text(l10n.trialsUsedUp),
                          const SizedBox(height: 12),
                          if (!ent.trialActive && ent.trialsLeft)
                            FilledButton(
                              onPressed: _busy ? null : _startTrial,
                              child: Text(l10n.startTrial),
                            ),
                        ],
                      ],
                    ),
            ),
          ),
          const SizedBox(height: 16),
          if (!_storeAvailable)
            Text(l10n.storeUnavailable, style: theme.textTheme.bodySmall)
          else ...[
            for (final p in _products)
              Card(
                child: ListTile(
                  title: Text(p.title),
                  subtitle: Text(p.description),
                  trailing: FilledButton(
                    onPressed: () => InAppPurchase.instance.buyNonConsumable(
                      purchaseParam: PurchaseParam(productDetails: p),
                    ),
                    child: Text('${l10n.subscribe} · ${p.price}'),
                  ),
                ),
              ),
            TextButton(
              onPressed: () => InAppPurchase.instance.restorePurchases(),
              child: Text(l10n.restorePurchases),
            ),
          ],
        ],
      ),
    );
  }
}
