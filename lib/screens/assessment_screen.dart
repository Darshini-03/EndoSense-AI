import 'package:flutter/material.dart';

import '../graphics/body_map.dart';
import '../services/api_service.dart';
import '../services/storage_service.dart';

class AssessmentScreen extends StatefulWidget {
  const AssessmentScreen({super.key});

  @override
  State<AssessmentScreen> createState() => _AssessmentScreenState();
}

class _AssessmentScreenState extends State<AssessmentScreen> {
  String selectedArea = 'None';
  bool isSubmitting = false;
  double? bmi;

  final _formKey = GlobalKey<FormState>();

  final ageController = TextEditingController();
  final heightController = TextEditingController();
  final weightController = TextEditingController();

  final Map<String, List<String>> symptomsByArea = {
    'Head': ['Headache', 'Dizziness', 'Migraine'],
    'Chest': ['Chest pain', 'Tightness', 'Discomfort'],
    'Abdomen': ['Abdominal pain', 'Bloating', 'Nausea'],
    'Left Arm': ['Pain', 'Numbness', 'Weakness'],
    'Right Arm': ['Pain', 'Numbness', 'Weakness'],
    'Left Leg': ['Pain', 'Swelling', 'Numbness'],
    'Right Leg': ['Pain', 'Swelling', 'Numbness'],
  };

  final Set<String> selectedSymptoms = {};

  List<String> get currentSymptoms =>
      symptomsByArea[selectedArea] ?? [];

  @override
  void dispose() {
    ageController.dispose();
    heightController.dispose();
    weightController.dispose();
    super.dispose();
  }

  String? validateNumber(
    String? value,
    String field,
    double minimum,
    double maximum,
  ) {
    if (value == null || value.trim().isEmpty) {
      return 'Please enter your $field';
    }

    final number = double.tryParse(value.trim());

    if (number == null ||
        !number.isFinite ||
        number < minimum ||
        number > maximum) {
      return 'Enter a valid value between $minimum and $maximum';
    }

    return null;
  }

  Future<void> submitAssessment() async {
    if (!_formKey.currentState!.validate()) return;

    if (selectedArea == 'None') {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please select a body area.'),
        ),
      );
      return;
    }

    if (selectedSymptoms.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please select at least one symptom.'),
        ),
      );
      return;
    }

    setState(() {
      isSubmitting = true;
    });

    try {
      final token = await StorageService.getToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please log in before submitting an assessment.');
      }

      final height = double.parse(heightController.text.trim());
      final weight = double.parse(weightController.text.trim());

      final calculatedBmi =
          weight / ((height / 100) * (height / 100));

      final response = await ApiService.post(
        '/assessments',
        {
          'symptom_data': {
            'body_areas': {
              selectedArea: selectedSymptoms.toList(),
            },
          },
          'measurement_data': {
            'age': int.parse(ageController.text.trim()),
            'height_cm': height,
            'weight_kg': weight,
          },
          'additional_information': {},
        },
        token: token,
      );

      if (!mounted) return;

      setState(() {
        bmi = calculatedBmi;
      });

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            response['message']?.toString() ??
                'Assessment submitted successfully!',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Submission failed: $e'),
          duration: const Duration(seconds: 5),
        ),
      );
    } finally {
      if (mounted) {
        setState(() {
          isSubmitting = false;
        });
      }
    }
  }

  Widget buildInputField({
    required String label,
    required TextEditingController controller,
    required String field,
    required double minimum,
    required double maximum,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: TextFormField(
        controller: controller,
        keyboardType: const TextInputType.numberWithOptions(
          decimal: true,
        ),
        decoration: InputDecoration(
          labelText: label,
          border: const OutlineInputBorder(),
          prefixIcon: const Icon(Icons.edit),
        ),
        validator: (value) =>
            validateNumber(value, field, minimum, maximum),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Health Assessment'),
        backgroundColor: Colors.teal,
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Body Symptom Assessment',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 22,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 12),
              const Text(
                'Choose the body area where you feel discomfort.',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 20),
              BodyMap(
                onAreaSelected: (area) {
                  setState(() {
                    selectedArea = area;
                    selectedSymptoms.clear();
                  });
                },
              ),
              const SizedBox(height: 20),
              if (selectedArea != 'None') ...[
                Text(
                  'Selected Body Area: $selectedArea',
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 16),
                const Text(
                  'Select Your Symptoms',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 10),
                ...currentSymptoms.map((symptom) {
                  return CheckboxListTile(
                    title: Text(symptom),
                    value: selectedSymptoms.contains(symptom),
                    activeColor: Colors.teal,
                    onChanged: (value) {
                      setState(() {
                        if (value == true) {
                          selectedSymptoms.add(symptom);
                        } else {
                          selectedSymptoms.remove(symptom);
                        }
                      });
                    },
                  );
                }),
              ],
              const SizedBox(height: 24),
              const Text(
                'Personal Measurements',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 16),
              buildInputField(
                label: 'Age (years)',
                controller: ageController,
                field: 'age',
                minimum: 18,
                maximum: 100,
              ),
              buildInputField(
                label: 'Height (cm)',
                controller: heightController,
                field: 'height',
                minimum: 80,
                maximum: 250,
              ),
              buildInputField(
                label: 'Weight (kg)',
                controller: weightController,
                field: 'weight',
                minimum: 20,
                maximum: 300,
              ),
              if (bmi != null) ...[
                const SizedBox(height: 8),
                Text(
                  'Your BMI: ${bmi!.toStringAsFixed(1)}',
                  style: const TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: Colors.teal,
                  ),
                ),
                const Text(
                  'BMI is an estimate and is not a diagnosis.',
                ),
              ],
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: isSubmitting ? null : submitAssessment,
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.teal,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.all(16),
                ),
                child: isSubmitting
                    ? const CircularProgressIndicator(
                        color: Colors.white,
                      )
                    : const Text(
                        'Submit Assessment',
                        style: TextStyle(fontSize: 16),
                      ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
