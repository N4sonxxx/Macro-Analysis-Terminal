//+------------------------------------------------------------------+
//|                                              Export_Calendar.mq5 |
//|                                      Macro Analysis Engine (AI)  |
//|                                                                  |
//| Description: Exports the entire USD economic calendar history    |
//|              to a CSV file for Python ingestion.                 |
//+------------------------------------------------------------------+
#property script_show_inputs

//--- input parameters
input datetime InpStartDate = D'2000.01.01 00:00:00'; // Start Date

//+------------------------------------------------------------------+
//| Script program start function                                    |
//+------------------------------------------------------------------+
void OnStart()
  {
   MqlCalendarValue values[];
   
   Print("Requesting calendar history from ", TimeToString(InpStartDate), " for USD...");
   
   // Get all calendar values for currency "USD"
   // Passing NULL for country_code ensures we don't accidentally filter out events if the broker uses a different format
   bool res = CalendarValueHistory(values, InpStartDate, TimeCurrent(), NULL, "USD");
   
   if(!res)
     {
      Print("Error getting calendar history. Error code: ", GetLastError());
      return;
     }
     
   int total_values = ArraySize(values);
   Print("Found ", total_values, " calendar events. Exporting to CSV...");
   
   if(total_values == 0)
     {
      Print("No events found. Make sure your broker provides historical calendar data.");
      return;
     }

   // Open file for writing
   string filename = "MT5_USD_Calendar.csv";
   int file_handle = FileOpen(filename, FILE_WRITE|FILE_CSV|FILE_ANSI, ",");
   
   if(file_handle == INVALID_HANDLE)
     {
      Print("Failed to open file for writing. Error: ", GetLastError());
      return;
     }

   // Write CSV Header
   FileWrite(file_handle, "Date", "Event_ID", "Event_Name", "Importance", "Actual_Value", "Forecast_Value", "Previous_Value");

   // Iterate through events
   int exported_count = 0;
   for(int i = 0; i < total_values; i++)
     {
      // Get event details to fetch the Name and Importance
      MqlCalendarEvent event_details;
      if(CalendarEventById(values[i].event_id, event_details))
        {
           // Format importance
           string importance_str = "Low";
           if(event_details.importance == CALENDAR_IMPORTANCE_HIGH) importance_str = "High";
           else if(event_details.importance == CALENDAR_IMPORTANCE_MODERATE) importance_str = "Medium";
           else if(event_details.importance == CALENDAR_IMPORTANCE_LOW) importance_str = "Low";
           
           // The values are stored as integers multiplied by the event multiplier
           // For simplicity in the script, we export the raw longs.
           // Python will handle scaling and surprise calculation.
           
           string date_str = TimeToString(values[i].time, TIME_DATE|TIME_MINUTES);
           
           // Handle missing values (-9223372036854775808 is ENUM_VALUE_NONE in MQL5)
           string actual_str = (values[i].actual_value == -9223372036854775808) ? "" : IntegerToString(values[i].actual_value);
           string forecast_str = (values[i].forecast_value == -9223372036854775808) ? "" : IntegerToString(values[i].forecast_value);
           string prev_str = (values[i].prev_value == -9223372036854775808) ? "" : IntegerToString(values[i].prev_value);
           
           // Clean event name of any commas to prevent CSV breakage
           string clean_name = event_details.name;
           StringReplace(clean_name, ",", " ");
           
           FileWrite(file_handle, 
                     date_str, 
                     IntegerToString(values[i].event_id), 
                     clean_name, 
                     importance_str, 
                     actual_str, 
                     forecast_str, 
                     prev_str);
                     
           exported_count++;
        }
     }
     
   FileClose(file_handle);
   Print("SUCCESS: Exported ", exported_count, " USD events to -> MQL5\\Files\\", filename);
  }
//+------------------------------------------------------------------+
