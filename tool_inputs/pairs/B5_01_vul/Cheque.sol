// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Cheque {
    address public signer;

    constructor() payable {
        signer = msg.sender;
    }

    receive() external payable {}

    function cash(address payable to, uint256 amount, uint8 v, bytes32 r, bytes32 s) external {
        bytes32 digest = keccak256(abi.encodePacked(address(this), block.chainid, to, amount));
        require(ecrecover(digest, v, r, s) == signer, "bad signature");
        to.transfer(amount);
    }
}
