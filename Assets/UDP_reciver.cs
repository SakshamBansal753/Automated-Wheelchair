using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Collections.Concurrent;
using UnityEngine;

public class UDPReceiver : MonoBehaviour
{
    public int port = 5055;

    // Thread-safe queue
    private ConcurrentQueue<string> messageQueue = new ConcurrentQueue<string>();

    public string lastCommand = "STOP";

    private UdpClient udpClient;
    private Thread receiveThread;

    void Start()
    {
        receiveThread = new Thread(ReceiveLoop);
        receiveThread.IsBackground = true;
        receiveThread.Start();

        Debug.Log("✅ UDP Receiver started on port " + port);
    }

    void ReceiveLoop()
    {
        udpClient = new UdpClient(port);
        IPEndPoint remoteEndPoint = new IPEndPoint(IPAddress.Any, port);

        while (true)
        {
            try
            {
                byte[] data = udpClient.Receive(ref remoteEndPoint);
                string msg = Encoding.UTF8.GetString(data);

                // Enqueue message (thread-safe)
                messageQueue.Enqueue(msg);
            }
            catch
            {
                // Socket closed on quit
                break;
            }
        }
    }

    void Update()
    {
        // Apply messages on MAIN THREAD
        while (messageQueue.TryDequeue(out string msg))
        {
            lastCommand = msg;
            Debug.Log("📡 Received command: " + msg);
        }
    }

    void OnApplicationQuit()
    {
        receiveThread?.Abort();
        udpClient?.Close();
    }
}