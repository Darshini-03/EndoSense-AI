import 'package:flutter/material.dart';

import '../services/api_service.dart';
import '../services/storage_service.dart';

class HealthDataScreen extends StatefulWidget {
  const HealthDataScreen({super.key});

  @override
  State<HealthDataScreen> createState() => _HealthDataScreenState();
}

class _HealthDataScreenState extends State<HealthDataScreen> {
  final _formKey = GlobalKey<FormState>();

  final _weight = TextEditingController();
  final _systolic = TextEditingController();
  final _diastolic = TextEditingController();
  final _glucose = TextEditingController();
  final _heartRate = TextEditingController();
  final _notes = TextEditingController();

  DateTime _selectedDate = DateTime.now();
  bool _loading = false;
  bool _saving = false;

  List<dynamic> _records = [];

  String _formatDate(DateTime date) {
    return '${date.year}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}';
  }

  @override
  void initState() {
    super.initState();
    _loadRecords();
  }

  @override
  void dispose() {
    _weight.dispose();
    _systolic.dispose();
    _diastolic.dispose();
    _glucose.dispose();
    _heartRate.dispose();
    _notes.dispose();
    super.dispose();
  }

  Future<void> _loadRecords() async {
    setState(() => _loading = true);

    try {
      final token = await StorageService.getToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      final response = await ApiService.get('/health-data', token: token);

      if (!mounted) return;

      setState(() {
        _records = response['health_data'] ?? [];
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Could not load health data: $e')));
    } finally {
      if (mounted) setState(() => _loading = false);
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

  String? _validateNumber(String? value) {
    if (value == null || value.trim().isEmpty) return null;

    final number = double.tryParse(value.trim());

    if (number == null || number <= 0) {
      return 'Enter a valid positive number';
    }

    return null;
  }

  Future<void> _saveRecord() async {
    if (!_formKey.currentState!.validate()) return;

    final data = <String, dynamic>{
      'log_date': _formatDate(_selectedDate),
      'notes': _notes.text.trim(),
    };

    void addValue(
      String key,
      TextEditingController controller, {
      bool integer = false,
    }) {
      if (controller.text.trim().isNotEmpty) {
        final number = double.parse(controller.text.trim());
        data[key] = integer ? number.toInt() : number;
      }
    }

    addValue('weight_kg', _weight);
    addValue('systolic_bp', _systolic, integer: true);
    addValue('diastolic_bp', _diastolic, integer: true);
    addValue('glucose_mg_dl', _glucose);
    addValue('heart_rate_bpm', _heartRate, integer: true);

    if (data.length <= 2) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Enter at least one health measurement.')),
      );
      return;
    }

    setState(() => _saving = true);

    try {
      final token = await StorageService.getToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      await ApiService.post('/health-data', data, token: token);

      _weight.clear();
      _systolic.clear();
      _diastolic.clear();
      _glucose.clear();
      _heartRate.clear();
      _notes.clear();

      setState(() => _selectedDate = DateTime.now());

      await _loadRecords();

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Health data saved successfully!'),
          backgroundColor: Colors.green,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Failed to save health data: $e')));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Widget _field(
    String label,
    TextEditingController controller, {
    String? suffix,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: TextFormField(
        controller: controller,
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        validator: _validateNumber,
        decoration: InputDecoration(
          labelText: label,
          suffixText: suffix,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
    );
  }

  Widget _recordCard(dynamic item) {
    final values = <String>[];

    void add(String label, dynamic value, String unit) {
      if (value != null) values.add('$label: $value $unit');
    }

    add('Weight', item['weight_kg'], 'kg');
    add(
      'Blood pressure',
      item['systolic_bp'] != null && item['diastolic_bp'] != null
          ? '${item['systolic_bp']}/${item['diastolic_bp']}'
          : item['systolic_bp'] ?? item['diastolic_bp'],
      'mmHg',
    );
    add('Glucose', item['glucose_mg_dl'], 'mg/dL');
    add('Heart rate', item['heart_rate_bpm'], 'bpm');

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: const CircleAvatar(
          backgroundColor: Color(0xFFEAF1FF),
          child: Icon(Icons.monitor_heart, color: Colors.blue),
        ),
        title: Text(
          item['log_date']?.toString() ?? '',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Text(values.join('\n')),
        isThreeLine: values.length > 1,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Health Data Monitoring'),
        backgroundColor: const Color(0xFF356AC3),
        foregroundColor: Colors.white,
      ),
      body: RefreshIndicator(
        onRefresh: _loadRecords,
        child: ListView(
          padding: const EdgeInsets.all(18),
          children: [
            const Text(
              'Monitor Your Health',
              style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 6),
            const Text(
              'Record your health measurements and monitor them over time.',
              style: TextStyle(color: Colors.grey),
            ),
            const SizedBox(height: 20),

            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Add Health Measurements',
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 18),

                      _field('Weight', _weight, suffix: 'kg'),
                      _field(
                        'Systolic Blood Pressure',
                        _systolic,
                        suffix: 'mmHg',
                      ),
                      _field(
                        'Diastolic Blood Pressure',
                        _diastolic,
                        suffix: 'mmHg',
                      ),
                      _field('Blood Glucose', _glucose, suffix: 'mg/dL'),
                      _field('Heart Rate', _heartRate, suffix: 'bpm'),

                      OutlinedButton.icon(
                        onPressed: _selectDate,
                        icon: const Icon(Icons.calendar_month),
                        label: Text('Date: ${_formatDate(_selectedDate)}'),
                      ),

                      const SizedBox(height: 16),

                      TextFormField(
                        controller: _notes,
                        maxLines: 3,
                        decoration: InputDecoration(
                          labelText: 'Additional Notes',
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(12),
                          ),
                        ),
                      ),

                      const SizedBox(height: 18),

                      SizedBox(
                        width: double.infinity,
                        height: 48,
                        child: ElevatedButton.icon(
                          onPressed: _saving ? null : _saveRecord,
                          icon: const Icon(Icons.save),
                          label: Text(
                            _saving ? 'Saving...' : 'Save Health Data',
                          ),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: const Color(0xFF356AC3),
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
              'Your Health Records',
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 12),

            if (_loading)
              const Center(child: CircularProgressIndicator())
            else if (_records.isEmpty)
              const Center(
                child: Padding(
                  padding: EdgeInsets.all(24),
                  child: Text('No health measurements recorded yet.'),
                ),
              )
            else
              ..._records.map(_recordCard),
          ],
        ),
      ),
    );
  }
}
