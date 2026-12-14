using UnityEngine;

public class CenterOfMassFix : MonoBehaviour
{
    void Start()
    {
        Rigidbody rb = GetComponent<Rigidbody>();

        // Lower and center the mass
        rb.centerOfMass = new Vector3(0f, -0.6f, 0f);
    }
}