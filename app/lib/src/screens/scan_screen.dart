import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../l10n/app_localizations.dart';
import '../config.dart';
import '../models.dart';
import '../state/app_state.dart';
import '../word_count.dart';
import 'common.dart';
import 'result_screen.dart';

class ScanScreen extends StatefulWidget {
  const ScanScreen({super.key});

  @override
  State<ScanScreen> createState() => _ScanScreenState();
}

class _ScanScreenState extends State<ScanScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabs = TabController(length: 2, vsync: this);
  final _text = TextEditingController();
  int _words = 0;
  bool _busy = false;
  String? _fileName;
  List<int>? _fileBytes;

  @override
  void initState() {
    super.initState();
    _text.addListener(() => setState(() => _words = countWords(_text.text)));
  }

  @override
  void dispose() {
    _tabs.dispose();
    _text.dispose();
    super.dispose();
  }

  Future<void> _pick() async {
    final files = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['pdf', 'docx', 'txt'],
    );
    if (files.isEmpty) return;
    final bytes = await files.first.readAsBytes();
    if (!mounted) return;
    if (bytes.length > AppConfig.maxFileBytes) {
      showError(context, ApiException(413, 'file_too_large'));
      return;
    }
    setState(() {
      _fileName = files.first.name;
      _fileBytes = bytes;
    });
  }

  Future<void> _scan() async {
    final state = context.read<AppState>();
    setState(() => _busy = true);
    try {
      final ScanResult result = _tabs.index == 0
          ? await state.backend.scanText(_text.text)
          : await state.backend.scanFile(
              _fileName!,
              Uint8List.fromList(_fileBytes!),
            );
      if (!mounted) return;
      await Navigator.of(context).push(
        MaterialPageRoute<void>(builder: (_) => ResultScreen(result: result)),
      );
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
      state.refreshEntitlement();
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final over = _words > AppConfig.maxWords;
    final near = !over && _words > AppConfig.maxWords * 0.9;
    final ent = context.watch<AppState>().entitlement;
    // While the keyboard is open, hide the tabs and the banner so the text field
    // keeps enough height to show the line being edited.
    final keyboardOpen = View.of(context).viewInsets.bottom > 0;
    final canSubmit =
        !_busy &&
        (_tabs.index == 0 ? (_words > 0 && !over) : _fileBytes != null);

    return Constrained(
      maxWidth: 900,
      child: Column(
        children: [
          if (!keyboardOpen)
            TabBar(
              controller: _tabs,
              onTap: (_) => setState(() {}),
              tabs: [
                Tab(icon: const Icon(Icons.content_paste), text: l10n.tabPaste),
                Tab(icon: const Icon(Icons.upload_file), text: l10n.tabUpload),
              ],
            ),
          if (ent != null && !ent.canScan && !keyboardOpen)
            MaterialBanner(
              content: Text(l10n.needEntitlement),
              leading: const Icon(Icons.info_outline),
              actions: const [SizedBox.shrink()],
            ),
          Expanded(
            child: TabBarView(
              controller: _tabs,
              children: [
                Padding(
                  padding: EdgeInsets.all(keyboardOpen ? 8 : 16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Expanded(
                        child: TextField(
                          key: const Key('scan-text'),
                          controller: _text,
                          maxLines: null,
                          expands: true,
                          textAlignVertical: TextAlignVertical.top,
                          scrollPadding: const EdgeInsets.all(48),
                          keyboardType: TextInputType.multiline,
                          decoration: InputDecoration(
                            hintText: l10n.pasteHint,
                            border: const OutlineInputBorder(),
                          ),
                        ),
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Icon(
                            over
                                ? Icons.error_outline
                                : (near ? Icons.warning_amber : Icons.notes),
                            size: 18,
                            color: over ? theme.colorScheme.error : null,
                          ),
                          const SizedBox(width: 6),
                          Expanded(
                            child: Text(
                              over
                                  ? l10n.wordLimitWarning(AppConfig.maxWords)
                                  : near
                                  ? l10n.wordLimitNear(AppConfig.maxWords)
                                  : l10n.wordCount(_words, AppConfig.maxWords),
                              key: const Key('word-count'),
                              style: TextStyle(
                                color: over ? theme.colorScheme.error : null,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(
                        Icons.description_outlined,
                        size: 64,
                        color: theme.colorScheme.primary,
                      ),
                      const SizedBox(height: 12),
                      Text(l10n.fileFormats, textAlign: TextAlign.center),
                      const SizedBox(height: 16),
                      OutlinedButton.icon(
                        onPressed: _busy ? null : _pick,
                        icon: const Icon(Icons.folder_open),
                        label: Text(l10n.chooseFile),
                      ),
                      if (_fileName != null) ...[
                        const SizedBox(height: 12),
                        Text(l10n.selectedFile(_fileName!)),
                      ],
                    ],
                  ),
                ),
              ],
            ),
          ),
          Padding(
            padding: EdgeInsets.fromLTRB(16, 0, 16, keyboardOpen ? 8 : 16),
            child: SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                key: const Key('scan-button'),
                onPressed: canSubmit ? _scan : null,
                icon: _busy
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.search),
                label: Text(_busy ? l10n.scanning : l10n.scanButton),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
