
#define MAXCHANNELS 4  // number of MFCs
#define MFC_OUT_PINS \
  { 0, 1, 2, 3 }  //pins on DAC board, to be corrected, just need to put something now
#define MFC_IN_PINS \
  { 4, 5, 6, 7 }  //pins on ADC board, idem, in the same order to link MFC devices' In/Out
#define N_ADC_SAMPLES 400
#define AD5593_I2C_ADDR_0 B00010000
#define CMD_BUFFER_SIZE 65
#define MAX_VALVES_PER_CMD 16
#define MAX_PWM_VAL 255
#define ANALOG_OUT_PIN_1 2
#define ANALOG_OUT_PIN_2 3

// #define DEBUG  //comment out for production

#include <Wire.h>     // For I2C communication
#include "AD5593R.h"  //Include the AD5593 Library.
#include "QuickMedianLib.h"
#include <string.h>


AD5593R ad5593({});  // Create an AD5593 object

uint8_t mfcOutPins[] = MFC_OUT_PINS;
uint8_t mfcInPins[] = MFC_IN_PINS;

// store which and how many MFCs are active, don't assume channel No array sorted
uint8_t nActiveMFCs = 0;             // use this as highest index for activeMFCinds as well
uint8_t activeMFCinds[MAXCHANNELS];  // reserve enough space
// for adaptability (if DAC board uses different pin numbering), keep another array with DAC pins
uint8_t activeMFCoutPins[MAXCHANNELS];  // reserve enough space
uint8_t activeADCpins[MAXCHANNELS];     //which ADC pin is linked to this ADC? -> MFC2ADClookup!

uint8_t* ADC2MFClookup = new uint8_t[ad5593.get_numADCs()];  // device-dependent property
uint8_t* MFC2ADClookup = new uint8_t[ad5593.get_numADCs()];  // device-dependent property

// float mfcFeedback[sizeof(activeMFCinds)/sizeof(activeMFCinds[0])][N_ADC_SAMPLES] = {0};
uint16_t mfcFeedback[MAXCHANNELS][N_ADC_SAMPLES] = { 0 };  //use int16 for space efficiency IFF int<->float map is linear!
uint16_t currVal = 0;
#ifdef DEBUG
unsigned long samplePeriod = micros();
#endif


void setup() {
  // Serial.begin(115200);
  // Serial.begin(9600);
  Serial.begin(38400);
  Serial.println("in setup");
  // Serial.println("here");  //strange corruption happening with "here"

  // enable internal reference
  // set up DAC / ADC
  // uint8_t mfcOutPins[] = MFC_OUT_PINS;
  // bool mfcOutBytes[8] = {false};
  // uint8_t mfcInPins[] = MFC_IN_PINS;
  // bool mfcInBytes[8] = {false};
  ad5593.enable_internal_Vref();
  ad5593.set_DAC_max_2x_Vref();
  ad5593.set_ADC_max_2x_Vref();

  for (uint8_t i = 0; i < MAXCHANNELS; i++) {
    // mfcOutBytes[mfcOutPins[i]] = true;
    // mfcInBytes[mfcInPins[i]] = true;
    ad5593.configure_DAC(mfcOutPins[i]);
    ad5593.write_DAC(i, 0.);
    ad5593.configure_ADC(mfcInPins[i]);

    ADC2MFClookup[mfcInPins[i]] = i;
    // MFC2ADClookup[mfcOutPins[i]] = mfcInPins[i];
  }

  for (int p = 22; p <= 53; p++) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }

  // set analog output pins
  pinMode(ANALOG_OUT_PIN_1, OUTPUT);
  pinMode(ANALOG_OUT_PIN_2, OUTPUT);
}


void loop() {
  /* 26/02 rewritten to avoid String object, use C-style strings*/
  if (Serial.available() > 0) {
    char command[CMD_BUFFER_SIZE];
    // read input from buffer and Null-terminate it
    int bytesRead = Serial.readBytesUntil('\n', command, CMD_BUFFER_SIZE - 1);  //read to first whitespace
    if (bytesRead > 0) {
      command[bytesRead] = '\0';  // Null-terminate the string
      // Serial.println(command); // this debugging nonsense makes reading responses much more annoying
    }
    if ((bytesRead >= 2) && (uint8_t(command[0]) > 253) && (uint8_t(command[1]) > 253)) {  //python serial sends FE,FE or FF,FF when opening
      // cut the first two chars
      for (int i = 2; i <= bytesRead; i++) {  //also copy \0 byte
        command[i - 2] = command[i];
      }
#ifdef DEBUG
      // Serial.println("condition matched");
      // Serial.println(bytesRead);
      // Serial.print("corrected command :");
      // Serial.println(command);
#endif
      // return; // causes next run of loop() (no "unknown command" printed)
    }
    // String command = Serial.readStringUntil('\n');

    // command[Serial.indexOf('\n')] = '\0'; // Null-terminate the string
    // char* found = strchr(command, '\n');
    // if (found == NULL)  Serial.println("no newline in string!"); //yes, there isn't
    // command.trim();  // Remove extra spaces

    // for DEBUGGING
    // #ifdef DEBUG
    // char* found = strchr(command, '\0');
    // if (found == NULL)  Serial.println("no EOL in string!");
    // else {
    //   Serial.print("Found at position ");
    //   Serial.println(found - command + 1);
    // }
    // #endif

    // if (command.startsWith("setMFC")) {
    if (strncmp(command, "setMFC", 6) == 0) {
      // char shortCmd[bytesRead];
      // setMFC(strncpy(shortCmd, command, bytesRead));
      setMFC(command);
      // } else if (command.startsWith("getMFC")) {
    } else if (strncmp(command, "getMFC", 6) == 0) {
      float result = getMFC(command);
      Serial.println(result, 4);
      // } else if (command.startsWith("setValve")) {
    } else if (strncmp(command, "setValves", 9) == 0) {
      setValves(command);
      // } else if (command.startsWith("sendBytes")==0) {
    } else if (strncmp(command, "sendBytes", 9) == 0) {
      sendBytes(command);
    } else if (strncmp(command, "writeAll", 8) == 0) {
      write_all_ADCmedians();
    } else if (strncmp(command, "analogOut",9) == 0){
      setAnalogOut(command);
    }
    else {
      Serial.println("Unknown command.");
    }
  }

  readallActiveADCs_new();
  // readallActiveADCs();
}

int sendBytes(char* command) {
  // uint8_t registByte = (uint8_t)(command.substring(10, 11).toInt());
  // uint8_t data = (uint8_t)(command.substring(11, 12).toInt());
  uint8_t registByte = command[10];
  uint8_t data = command[11];
  return ad5593.writeRegister(registByte, data);
}

void setMFC(char* command) {
  /*#ifdef DEBUG
  Serial.println("argument received");
  Serial.print("argument is ");
  Serial.println(command);
#endif*/

  uint8_t MFCno;
  // uint8_t beforeDecimal;
  // int behindDecimal;
  char voltageStr[8] = { '\0' };
  /* command is made of string "setMFC <int index> <float voltage>" */
  // Use sscanf to parse the command
  // for (int i=0;i<15;i++){
  //   Serial.print(int(command[i]));
  //   Serial.print(" ");
  // }
  // if (sscanf(command, "setMFC %d.%d %d", &MFCno, &beforeDecimal, &behindDecimal) == 3) {
  if (sscanf(command, "setMFC %d %s", &MFCno, &voltageStr) == 2) {
    // float voltage = command.substring(9).toFloat();  // Extract voltage
    float voltage = atof(voltageStr);

#ifdef DEBUG
    Serial.print("voltageStr:");
    Serial.print(voltageStr);
    Serial.print("set voltage: ");
    Serial.print(voltage);
    Serial.print("at MFC no: ");
    Serial.println(MFCno);
#endif
    if (MFCno >= MAXCHANNELS || MFCno < 0) {  //invalid command
      Serial.print("requested MFCno ");
      Serial.println(MFCno);
      return;
    }
    if (voltage >= 0. && voltage <= 5.) {
      ad5593.write_DAC(MFCno, voltage);              // Output to DAC channel 0, change if needed.
      if (voltage > 0. && !_isAlreadyActive(MFCno))  // add to list of active MFCs if necessary
      {
        activeMFCinds[nActiveMFCs] = MFCno;
        activeMFCoutPins[nActiveMFCs] = mfcOutPins[MFCno];
        activeADCpins[nActiveMFCs] = mfcInPins[MFCno];  //which ADC pin is linked to this ADC? -> MFC2ADClookup!
        // ADC2MFClookup[mfcInPins[MFCno]] = MFCno; // unnecessary, mapping doesn't change at runtime

        nActiveMFCs++;
      } else if (voltage == 0. && _isAlreadyActive(MFCno))  //turn off MFC, comparison is risky
      {
        // find the value
        for (int i = 0; i < nActiveMFCs; i++) {
          if (MFCno == activeMFCinds[i]) {
            //remove it by shifting the rest
            for (int j = i; j < nActiveMFCs - 1; j++) {
              activeMFCinds[j] = activeMFCinds[j + 1];
              activeMFCoutPins[j] = activeMFCoutPins[j + 1];
              activeADCpins[j] = activeADCpins[j + 1];
            }
          }
        }
        //update count
        nActiveMFCs--;
      }
    }
#ifdef DEBUG
    else {
      Serial.println("Voltage out of range (0-5V).");
    }
  } else {
    Serial.println("wrong command syntax");
#endif
  }
}

bool _isAlreadyActive(uint8_t MFCno) {
  for (int i = 0; i < nActiveMFCs; i++) {
    if (MFCno == activeMFCinds[i]) return true;
  }
  return false;
}


/*void handleADC() {
  float sum = 0;
  for (int i = 0; i < 100; i++) {
    uint16_t adcValue = ad5593.readADC(0); // Read ADC channel 0, change if needed.
    // 16 bit word returned by ad5593: D15(MSB)=0, D14-12=<ADC channel address>, D11-0=<data>
    // float voltage = (float)adcValue / 4095.0 * 5.0; // Convert ADC value to voltage
    float voltage = ad5593.convertAdc2volt(adcValue);
    sum += voltage;
    delay(1); // 1ms delay for 100ms window
  }
  float averageVoltage = sum / 100.0;
  Serial.print("ADC input: ");
  Serial.println(averageVoltage);
}*/

float getMFC(char* command) {
  // uint8_t MFCno = (uint8_t)(command.substring(7, 8).toInt());
  uint8_t MFCno;
  if (sscanf(command, "getMFC %d", &MFCno) == 1) {
    if (MFCno >= MAXCHANNELS || MFCno < 0) {
      return -1;  //invalid command
    }
    if (!_isAlreadyActive(MFCno)) {
      return -1.;  //inactive ADC
    }
    // return _getMedian(MFCno); //if stored as float
#ifdef DEBUG
    Serial.println(_getMedian(MFCno));
    Serial.println(ad5593.convertAdc2volt(_getMedian((uint8_t)(MFCno & 0xFF))));
#endif
    return ad5593.convertAdc2volt(_getMedian((MFCno & 0xFF)));  //if stored as uint16_t
  } else
    return -1.;
}

uint16_t _getMedian(uint8_t MFCno) {
  // long timeCount = micros();
  //for simplicity, always take full array
  // return QuickMedian<float>::GetMedian(mfcFeedback[MFCno], N_ADC_SAMPLES);
  return QuickMedian<uint16_t>::GetMedian(mfcFeedback[MFCno], N_ADC_SAMPLES);
  // timeCount = micros() - timeCount;
}

uint16_t _get_average(uint8_t MFCno) {
  unsigned long sum = 0;  //I need at least 12+ceiling(log2(N_ADC_SAMPLES) bits, currently 21
  for (int i = 0; i < N_ADC_SAMPLES; i++) {
    sum += mfcFeedback[MFCno][i];
  }
  return (uint16_t)(sum / N_ADC_SAMPLES);
}

void write_all_ADCmedians() {
  Serial.println("medians of all mfcFeedback arrays: ");
  Serial.print("# active MFCs ");
  Serial.println(nActiveMFCs);
  for (int i = 0; i < MAXCHANNELS; i++) {
    Serial.println(_getMedian(i));
    Serial.println(ad5593.convertAdc2volt(_getMedian(i)));
  }
}

void setValves(char* command) {
  // String digitalValues = command.substring(8);  // Extract digital values
  // String substr = command.substring(8); // Extract digital values

  char leftoverPins[CMD_BUFFER_SIZE - 9] = { '\0' };  //max command size minus "setValves "
  char pinValues[MAX_VALVES_PER_CMD] = { '\0' };      //arbitrary maximum size of command, document this
  if (sscanf(command, "setValves %s %s", leftoverPins, pinValues) != 2) {
    Serial.println("faulty argument syntax");
    return;
  }
#ifdef DEBUG
  Serial.println(leftoverPins);
  Serial.println(pinValues);
#endif
  uint8_t nPins = 0;
  short thisPin;
  while (sscanf(leftoverPins, "%d,%s", &thisPin, leftoverPins) == 2) {
    // >0, not ==2 , because last pin will not match " %s"
    // -->FAILS, because leftoverPins is not assigned new value anymore (never empty), endless loop
    digitalWrite(thisPin, (pinValues[nPins] == '1'));  //set to HIGH if value is 1
#ifdef DEBUG
    Serial.print("Digital pin ");
    Serial.print(thisPin);
    Serial.print(" is set to ");
    Serial.println(pinValues[nPins] == '1');
    // Serial.println(leftoverPins);
#endif
    nPins++;
  }
  // take care of last pin, thisPin has already been assigned by sscanf
  digitalWrite(thisPin, (pinValues[nPins] == '1'));
}


void setAnalogOut(char* command) {
  uint8_t pinNo;
  char voltageStr[8] = { '\0' };
  // Serial.println(command);
  // Serial.println(sscanf(command, "analogOut %d %s", &pinNo, &voltageStr));
  /* command is made of string "analogOut <int index> <float voltage>" */
  if (sscanf(command, "analogOut %d %s", &pinNo, &voltageStr) == 2) {
    // float voltage = command.substring(9).toFloat();  // Extract voltage
    float voltage = atof(voltageStr);
    int pwmVal = (int)(voltage / 5. * MAX_PWM_VAL);
    // Serial.print(pinNo);
    // Serial.print('\t');
    // Serial.print(voltage);
    // Serial.print('\t');
    // Serial.println(pwmVal);
    analogWrite(pinNo, pwmVal);
  }
}


void readallActiveADCs() {  // this function causes trouble, somehow locks up the serial port
  uint8_t nBytes = sizeof(uint16_t) * nActiveMFCs;
  // uint16_t * data = new uint16_t[nBytes]; //should I reserve here, mod library and pass pointers?
  uint16_t* adcComms = ad5593.read_ADC_seq(activeADCpins, nActiveMFCs, false);  //no repeat
  // unpack data from all channels, add to arrays
#ifdef DEBUG
  if (currVal % 150 == 0)
    Serial.println("new ADC read");
#endif
  for (uint8_t i = 0; i < nActiveMFCs; i++) {
    uint16_t* thisMFC = ad5593.extractAdcValue(adcComms[i]);  //returns array {value, channel}
    // mfcFeedback[ADC2MFClookup[thisMFC[1]]] [currVal] = ad5593.convertAdc2volt(thisMFC[0]);
    mfcFeedback[ADC2MFClookup[thisMFC[1]]][currVal] = thisMFC[0];
#ifdef DEBUG
    if (currVal % 200 == 0) {
      Serial.print(adcComms[i]);
      Serial.print("  ");
      Serial.print(thisMFC[0]);
      Serial.print("  ");
      Serial.print(thisMFC[1]);
      Serial.print("  ");
      Serial.print(ADC2MFClookup[thisMFC[1]]);
      Serial.print("  ");
      Serial.println(mfcFeedback[ADC2MFClookup[thisMFC[1]]][currVal]);
    }
#endif
    // delete[] thisMFC; //declared as static again
  }
  delete[] adcComms;  // FREE THE MEMORY!!

  // Serial.println("end read");
  currVal = (currVal + 1) % (uint16_t)N_ADC_SAMPLES;
}


void readallActiveADCs_new() {
  for (uint8_t i = 0; i < nActiveMFCs; i++) {
    // mfcFeedback[i][currVal] = (uint16_t)(ad5593.read_ADC(mfcInPins[i]) * 4095 / 5.);
    mfcFeedback[activeMFCinds[i]][currVal] = ad5593.read_ADC(activeADCpins[i]);  //fix from 04/03 (?)
  }
  currVal = (currVal + 1) % (uint16_t)N_ADC_SAMPLES;
#ifdef DEBUG
  // get some idea about how long the cycle takes
  if (nActiveMFCs > 2 && currVal == 0) {
    unsigned long newSam = micros();
    Serial.print("sampling period [us]:  ");
    Serial.println((float(newSam - samplePeriod) / float(N_ADC_SAMPLES)));
    // Serial.println((newSam-samplePeriod/N_ADC_SAMPLES));
    samplePeriod = newSam;
  }
#endif
}
