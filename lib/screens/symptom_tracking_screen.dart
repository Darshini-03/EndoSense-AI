import 'package:flutter/material.dart';

import '../services/api_service.dart';
import '../services/storage_service.dart';

class SymptomTrackingScreen extends StatefulWidget {
  const SymptomTrackingScreen({super.key});

  @override
  State<SymptomTrackingScreen> createState() => _SymptomTrackingScreenState();
}

class _SymptomTrackingScreenState extends State<SymptomTrackingScreen> {
  final _formKey = GlobalKey<FormState>();

  final _symptomController = TextEditingController();
  final _durationController = TextEditingController();
  final _notesController = TextEditingController();

  int _severity = 5;
  DateTime _selectedDate = DateTime.now();

  bool _loading = false;
  bool _saving = false;

  List<dynamic> _symptoms = [];

  @override
  void initState() {
    super.initState();
    _loadSymptoms();
  }

  @override
  void dispose() {
    _symptomController.dispose();
    _durationController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  String _formatDate(DateTime date) {
    return '${date.year}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}';
  }

  Future<void> _loadSymptoms() async {
    setState(() => _loading = true);

    try {
      final token = await StorageService.getToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      final response = await ApiService.get('/symptoms', token: token);

      if (!mounted) return;

      setState(() {
        _symptoms = response['symptoms'] ?? [];
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('Could not load symptoms: $e')));
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  Future<void> _selectDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _selectedDate,
      firstDate: DateTime(2020),
      lastDate: DateTime.now(),
    );

    if (picked != null) {
      setState(() => _selectedDate = picked);
    }
  }

  Future<void> _saveSymptom() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _saving = true);

    try {
      final token = await StorageService.getToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      await ApiService.post('/symptoms', {
        'symptom_name': _symptomController.text.trim(),
        'severity': _severity,
        'log_date': _formatDate(_selectedDate),
        'duration': _durationController.text.trim(),
        'notes': _notesController.text.trim(),
      }, token: token);

      _symptomController.clear();
      _durationController.clear();
      _notesController.clear();

      setState(() {
        _severity = 5;
        _selectedDate = DateTime.now();
      });

      await _loadSymptoms();

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Symptom saved successfully!'),
          backgroundColor: Colors.green,
        ),
      );
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('Failed to save symptom: $e')));
    } finally {
      if (mounted) {
        setState(() => _saving = false);
      }
    }
  }

  Widget _buildTextField({
    required String label,
    required TextEditingController controller,
    String? hint,
    int maxLines = 1,
    String? Function(String?)? validator,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: TextFormField(
        controller: controller,
        maxLines: maxLines,
        validator: validator,
        decoration: InputDecoration(
          labelText: label,
          hintText: hint,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
    );
  }

  Widget _buildSymptomCard(dynamic item) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: const CircleAvatar(
          backgroundColor: Color(0xFFE5F5F2),
          child: Icon(Icons.monitor_heart_outlined, color: Color(0xFF168B78)),
        ),
        title: Text(
          item['symptom_name']?.toString() ?? 'Symptom',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Text(
          'Severity: ${item['severity']}/10\n'
          'Date: ${item['log_date']}\n'
          'Duration: ${item['duration'] ?? 'Not specified'}',
        ),
        isThreeLine: true,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Symptoms Tracking'),
        backgroundColor: const Color(0xFF168B78),
        foregroundColor: Colors.white,
      ),
      body: RefreshIndicator(
        onRefresh: _loadSymptoms,
        child: ListView(
          padding: const EdgeInsets.all(18),
          children: [
            const Text(
              'Track Your Symptoms',
              style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 6),
            const Text(
              'Record your symptoms and monitor changes over time.',
              style: TextStyle(color: Colors.grey),
            ),
            const SizedBox(height: 22),

            Card(
              elevation: 2,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Add New Symptom',
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 18),

                      _buildTextField(
                        label: 'Symptom Name',
                        controller: _symptomController,
                        hint: 'Example: Abdominal pain',
                        validator: (value) {
                          if (value == null || value.trim().isEmpty) {
                            return 'Please enter a symptom';
                          }
                          return null;
                        },
                      ),

                      const Text(
                        'Severity',
                        style: TextStyle(fontWeight: FontWeight.w600),
                      ),

                      Row(
                        children: [
                          Expanded(
                            child: Slider(
                              value: _severity.toDouble(),
                              min: 1,
                              max: 10,
                              divisions: 9,
                              activeColor: const Color(0xFF168B78),
                              label: _severity.toString(),
                              onChanged: (value) {
                                setState(() {
                                  _severity = value.round();
                                });
                              },
                            ),
                          ),
                          Text(
                            '$_severity/10',
                            style: const TextStyle(fontWeight: FontWeight.bold),
                          ),
                        ],
                      ),

                      const SizedBox(height: 12),

                      OutlinedButton.icon(
                        onPressed: _selectDate,
                        icon: const Icon(Icons.calendar_month),
                        label: Text('Date: ${_formatDate(_selectedDate)}'),
                      ),

                      const SizedBox(height: 16),

                      _buildTextField(
                        label: 'Duration',
                        controller: _durationController,
                        hint: 'Example: 2 hours',
                      ),

                      _buildTextField(
                        label: 'Additional Notes',
                        controller: _notesController,
                        hint: 'Describe how you feel...',
                        maxLines: 3,
                      ),

                      SizedBox(
                        width: double.infinity,
                        height: 48,
                        child: ElevatedButton.icon(
                          onPressed: _saving ? null : _saveSymptom,
                          icon: const Icon(Icons.save),
                          label: Text(_saving ? 'Saving...' : 'Save Symptom'),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: const Color(0xFF168B78),
                            foregroundColor: Colors.white,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),

            const SizedBox(height: 24),

            const Text(
              'Your Symptom History',
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 12),

            if (_loading)
              const Center(child: CircularProgressIndicator())
            else if (_symptoms.isEmpty)
              const Padding(
                padding: EdgeInsets.all(24),
                child: Center(child: Text('No symptoms recorded yet.')),
              )
            else
              ..._symptoms.map(_buildSymptomCard),
          ],
        ),
      ),
    );
  }
}
