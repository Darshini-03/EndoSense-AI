import 'package:flutter/material.dart';

import '../services/assessment_service.dart';

class AssessmentScreen extends StatefulWidget {
  const AssessmentScreen({super.key});

  @override
  State<AssessmentScreen> createState() => _AssessmentScreenState();
}

class _AssessmentScreenState extends State<AssessmentScreen> {
  final _formKey = GlobalKey<FormState>();

  final ageController = TextEditingController();
  final heightController = TextEditingController();
  final weightController = TextEditingController();
  final waistController = TextEditingController();
  final sleepController = TextEditingController();

  bool isLoading = false;

  String? stressLevel;

  final Map<String, bool> symptoms = {
    'acne': false,
    'fatigue': false,
    'hair_loss': false,
    'irregular_periods': false,
    'excessive_thirst': false,
  };

  @override
  void dispose() {
    ageController.dispose();
    heightController.dispose();
    weightController.dispose();
    waistController.dispose();
    sleepController.dispose();
    super.dispose();
  }

  String? validateNumber(
    String? value, {
    required String field,
    required double minimum,
    required double maximum,
    bool integerOnly = false,
    bool optional = false,
  }) {
    if (value == null || value.trim().isEmpty) {
      return optional ? null : 'Enter $field';
    }

    final number = double.tryParse(value.trim());

    if (number == null || !number.isFinite) {
      return 'Enter a valid $field';
    }

    if (number < minimum || number > maximum) {
      return '$field must be between $minimum and $maximum';
    }

    if (integerOnly && number != number.truncateToDouble()) {
      return '$field must be a whole number';
    }

    return null;
  }

  Widget inputField({
    required String label,
    required TextEditingController controller,
    required double minimum,
    required double maximum,
    bool integerOnly = false,
    bool optional = false,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: TextFormField(
        controller: controller,
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        decoration: InputDecoration(
          labelText: label,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
          suffixText: label.contains('Height')
              ? 'cm'
              : label.contains('Weight') || label.contains('Waist')
              ? 'kg/cm'
              : null,
        ),
        validator: (value) => validateNumber(
          value,
          field: label,
          minimum: minimum,
          maximum: maximum,
          integerOnly: integerOnly,
          optional: optional,
        ),
      ),
    );
  }

  Widget sectionTitle(String title) {
    return Padding(
      padding: const EdgeInsets.only(top: 20, bottom: 12),
      child: Text(
        title,
        style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
      ),
    );
  }

  Widget symptomCheckbox(String key, String label) {
    return CheckboxListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(label),
      value: symptoms[key],
      onChanged: (value) {
        setState(() {
          symptoms[key] = value ?? false;
        });
      },
    );
  }

  Future<void> submitAssessment() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }

    setState(() {
      isLoading = true;
    });

    final Map<String, dynamic> measurements = {
      'age': int.parse(ageController.text.trim()),
      'height_cm': double.parse(heightController.text.trim()),
      'weight_kg': double.parse(weightController.text.trim()),
    };

    if (waistController.text.trim().isNotEmpty) {
      measurements['waist_cm'] = double.parse(waistController.text.trim());
    }

    final Map<String, dynamic> additionalInformation = {};

    if (sleepController.text.trim().isNotEmpty) {
      additionalInformation['sleep_hours'] = double.parse(
        sleepController.text.trim(),
      );
    }

    if (stressLevel != null) {
      additionalInformation['stress_level'] = stressLevel;
    }

    try {
      final response = await AssessmentService.submitAssessment(
        symptoms: symptoms,
        measurements: measurements,
        additionalInformation: additionalInformation,
      );

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Assessment submitted successfully! ID: ${response['assessment_id']}',
          ),
          backgroundColor: Colors.green,
        ),
      );

      Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.toString()), backgroundColor: Colors.red),
      );
    } finally {
      if (mounted) {
        setState(() {
          isLoading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Health Assessment')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Complete your health assessment',
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              const Text(
                'Enter your measurements and select any symptoms '
                'you have experienced.',
              ),

              sectionTitle('Personal Measurements'),

              inputField(
                label: 'Age',
                controller: ageController,
                minimum: 18,
                maximum: 100,
                integerOnly: true,
              ),

              inputField(
                label: 'Height',
                controller: heightController,
                minimum: 80,
                maximum: 250,
              ),

              inputField(
                label: 'Weight',
                controller: weightController,
                minimum: 20,
                maximum: 300,
              ),

              inputField(
                label: 'Waist Measurement (Optional)',
                controller: waistController,
                minimum: 30,
                maximum: 250,
                optional: true,
              ),

              sectionTitle('Symptoms'),

              symptomCheckbox('acne', 'Acne'),
              symptomCheckbox('fatigue', 'Fatigue'),
              symptomCheckbox('hair_loss', 'Hair Loss'),
              symptomCheckbox('irregular_periods', 'Irregular Periods'),
              symptomCheckbox('excessive_thirst', 'Excessive Thirst'),

              sectionTitle('Lifestyle Information'),

              inputField(
                label: 'Sleep Hours (Optional)',
                controller: sleepController,
                minimum: 0,
                maximum: 24,
                optional: true,
              ),

              DropdownButtonFormField<String>(
                initialValue: stressLevel,
                decoration: const InputDecoration(
                  labelText: 'Stress Level (Optional)',
                  border: OutlineInputBorder(),
                ),
                items: const [
                  DropdownMenuItem(value: 'low', child: Text('Low')),
                  DropdownMenuItem(value: 'moderate', child: Text('Moderate')),
                  DropdownMenuItem(value: 'high', child: Text('High')),
                ],
                onChanged: (value) {
                  setState(() {
                    stressLevel = value;
                  });
                },
              ),

              const SizedBox(height: 28),

              SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton(
                  onPressed: isLoading ? null : submitAssessment,
                  child: isLoading
                      ? const CircularProgressIndicator(color: Colors.white)
                      : const Text(
                          'Submit Assessment',
                          style: TextStyle(fontSize: 16),
                        ),
                ),
              ),

              const SizedBox(height: 16),

              const Text(
                'This assessment is for preliminary awareness '
                'and educational purposes only. It is not a '
                'medical diagnosis.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 12, color: Colors.grey),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
